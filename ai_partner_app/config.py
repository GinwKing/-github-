"""Configuration loading and saving for the AI partner app.

Secrets are never hard-coded in the source tree. Resolution order:

    page inputs > environment variables > Streamlit Secrets > local user config > defaults

The local user config lives outside the repository (by default
``~/.ai_partner/config.json``) so it will not be committed to GitHub.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import urlparse

DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-chat"

PROJECT_ROOT = Path(__file__).resolve().parents[1]

ENV_KEYS = {
    "api_key": ("AI_PARTNER_API_KEY", "DEEPSEEK_API_KEY"),
    "base_url": ("AI_PARTNER_BASE_URL",),
    "model": ("AI_PARTNER_MODEL",),
    "enable_thinking": ("AI_PARTNER_ENABLE_THINKING",),
}

SECRET_KEYS = {
    "api_key": ("AI_PARTNER_API_KEY",),
    "base_url": ("AI_PARTNER_BASE_URL",),
    "model": ("AI_PARTNER_MODEL",),
    "enable_thinking": ("AI_PARTNER_ENABLE_THINKING",),
}


@dataclass
class AppConfig:
    api_key: str = ""
    base_url: str = DEFAULT_BASE_URL
    model: str = DEFAULT_MODEL
    enable_thinking: bool = False
    sources: dict[str, str] = field(default_factory=dict, repr=False, compare=False)

    def to_dict(self) -> dict[str, Any]:
        """Return only persistable fields (never metadata such as sources)."""
        return {
            "api_key": self.api_key.strip(),
            "base_url": self.base_url.strip(),
            "model": self.model.strip(),
            "enable_thinking": bool(self.enable_thinking),
        }


def default_config_path() -> Path:
    configured = os.environ.get("AI_PARTNER_CONFIG_FILE")
    if configured:
        return Path(configured).expanduser()
    return Path.home() / ".ai_partner" / "config.json"


def normalize_base_url(value: str) -> str:
    """Validate and normalize an OpenAI-compatible API root URL."""
    url = (value or "").strip().rstrip("/")
    if not url:
        return ""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("接口地址必须是完整的 http:// 或 https:// 地址，例如 https://api.deepseek.com")
    if parsed.path.rstrip("/").endswith("/chat/completions"):
        raise ValueError("请填写 API 根地址（如 https://api.deepseek.com），不要填完整的 chat/completions 路径")
    return url


def _to_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on", "enabled"}
    return False


def validate_config(config: AppConfig) -> list[str]:
    issues: list[str] = []
    if not config.api_key.strip():
        issues.append("请填写 API Key（也可通过环境变量或 Secrets 提供）。")
    try:
        if not normalize_base_url(config.base_url):
            issues.append("请填写 API 接口地址。")
    except ValueError as exc:
        issues.append(str(exc))
    if not config.model.strip():
        issues.append("请填写模型名称。")
    return issues


def mask_secret(value: str) -> str:
    value = value or ""
    if not value:
        return "未设置"
    if len(value) <= 7:
        return "****"
    return f"{value[:3]}...{value[-4:]}"


def load_local_config(path: Path | None = None) -> AppConfig:
    path = path or default_config_path()
    config = AppConfig()
    if not path.exists():
        return config
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return config
    if not isinstance(data, dict):
        return config

    config.api_key = str(data.get("api_key") or "").strip()
    config.base_url = str(data.get("base_url") or "").strip()
    config.model = str(data.get("model") or "").strip()
    config.enable_thinking = _to_bool(data.get("enable_thinking", False))

    if config.base_url:
        try:
            config.base_url = normalize_base_url(config.base_url)
        except ValueError:
            pass  # keep raw value so validation can show a useful message

    for name in ("api_key", "base_url", "model", "enable_thinking"):
        if data.get(name) not in (None, ""):
            config.sources[name] = "本机配置"
    return config


def save_local_config(config: AppConfig, path: Path | None = None) -> Path:
    issues = validate_config(config)
    if issues:
        raise ValueError("；".join(issues))

    path = path or default_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(path.name + ".tmp")
    temp_path.write_text(
        json.dumps(config.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    try:
        temp_path.chmod(0o600)
    except OSError:
        pass  # Windows does not always support POSIX permission bits
    temp_path.replace(path)
    return path


def clear_local_config(path: Path | None = None) -> bool:
    path = path or default_config_path()
    if path.exists():
        path.unlink()
        return True
    return False


def _load_dotenv_if_available() -> None:
    dotenv_file = PROJECT_ROOT / ".env"
    if not dotenv_file.exists():
        return
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv(dotenv_file, override=False)


def _get_secret(name: str) -> Any:
    try:
        import streamlit as st

        secrets = st.secrets
        value = secrets.get(name)
        if value in (None, ""):
            nested = secrets.get("ai_partner", {})
            if isinstance(nested, Mapping):
                value = nested.get(name)
        return value
    except Exception:
        return None


def _env_value(names: tuple[str, ...]) -> Any:
    for name in names:
        value = os.environ.get(name)
        if value not in (None, ""):
            return value
    return None


def resolve_config(
    local_path: Path | None = None,
    ui_overrides: Mapping[str, Any] | None = None,
) -> AppConfig:
    """Resolve configuration using the documented priority order."""
    _load_dotenv_if_available()

    config = AppConfig(
        base_url=DEFAULT_BASE_URL,
        model=DEFAULT_MODEL,
        sources={
            "base_url": "默认值",
            "model": "默认值",
            "api_key": "未设置",
            "enable_thinking": "默认值",
        },
    )

    def apply(values: Mapping[str, Any], source: str) -> None:
        for name in ("api_key", "base_url", "model", "enable_thinking"):
            if name not in values:
                continue
            raw = values[name]
            if name == "enable_thinking":
                if raw is None:
                    continue
                value: Any = _to_bool(raw)
            else:
                if raw is None or (isinstance(raw, str) and not raw.strip()):
                    continue
                value = str(raw).strip()
                if name == "base_url":
                    try:
                        value = normalize_base_url(value)
                    except ValueError:
                        pass  # validation will report this to the user
            setattr(config, name, value)
            config.sources[name] = source

    local = load_local_config(local_path)
    local_values = {name: getattr(local, name) for name in local.sources}
    apply(local_values, "本机配置")

    secret_values: dict[str, Any] = {}
    for name, secret_names in SECRET_KEYS.items():
        for secret_name in secret_names:
            value = _get_secret(secret_name)
            if value not in (None, ""):
                secret_values[name] = value
                break
    apply(secret_values, "Secrets")

    env_values: dict[str, Any] = {}
    for name, env_names in ENV_KEYS.items():
        value = _env_value(env_names)
        if value is not None:
            env_values[name] = value
    apply(env_values, "环境变量")

    if ui_overrides:
        apply(dict(ui_overrides), "当前页面")
    return config
