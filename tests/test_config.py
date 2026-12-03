import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ai_partner_app.config import (
    AppConfig,
    clear_local_config,
    load_local_config,
    normalize_base_url,
    resolve_config,
    save_local_config,
    validate_config,
)
from ai_partner_app.session_store import SessionStore

SECRET_ENV_KEYS = [
    "AI_PARTNER_API_KEY",
    "AI_PARTNER_BASE_URL",
    "AI_PARTNER_MODEL",
    "AI_PARTNER_ENABLE_THINKING",
    "AI_PARTNER_CONFIG_FILE",
    "AI_PARTNER_SESSION_DIR",
    "DEEPSEEK_API_KEY",
]


class ConfigTests(unittest.TestCase):
    def test_normalize_base_url(self):
        self.assertEqual(
            normalize_base_url(" https://api.deepseek.com/ "),
            "https://api.deepseek.com",
        )
        self.assertEqual(
            normalize_base_url("http://localhost:11434/v1"),
            "http://localhost:11434/v1",
        )
        with self.assertRaises(ValueError):
            normalize_base_url("api.deepseek.com")
        with self.assertRaises(ValueError):
            normalize_base_url("https://api.deepseek.com/chat/completions")

    def test_validate_config_requires_key_and_model(self):
        issues = validate_config(AppConfig(api_key="", model=""))
        self.assertTrue(any("API Key" in issue for issue in issues))
        self.assertTrue(any("模型名称" in issue for issue in issues))

    def test_save_load_clear_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            config = AppConfig(
                api_key="local-key",
                base_url="https://local.example",
                model="local-model",
                enable_thinking=True,
            )
            save_local_config(config, path)
            loaded = load_local_config(path)
            self.assertEqual(loaded.api_key, "local-key")
            self.assertEqual(loaded.base_url, "https://local.example")
            self.assertEqual(loaded.model, "local-model")
            self.assertTrue(loaded.enable_thinking)
            self.assertTrue(clear_local_config(path))
            self.assertFalse(path.exists())
            self.assertFalse(clear_local_config(path))

    def test_resolve_precedence(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            local_path = tmp_path / "config.json"
            save_local_config(
                AppConfig(
                    api_key="local-key",
                    base_url="https://local.example",
                    model="local-model",
                ),
                local_path,
            )
            env = {key: "" for key in SECRET_ENV_KEYS}
            env.update(
                {
                    "AI_PARTNER_API_KEY": "env-key",
                    "AI_PARTNER_BASE_URL": "https://env.example",
                    "AI_PARTNER_MODEL": "env-model",
                }
            )
            with patch.dict(os.environ, env, clear=False), patch(
                "ai_partner_app.config.PROJECT_ROOT", tmp_path
            ):
                resolved = resolve_config(local_path=local_path)
                self.assertEqual(resolved.api_key, "env-key")
                self.assertEqual(resolved.base_url, "https://env.example")
                self.assertEqual(resolved.sources["api_key"], "环境变量")

                overridden = resolve_config(
                    local_path=local_path,
                    ui_overrides={"api_key": "ui-key"},
                )
                self.assertEqual(overridden.api_key, "ui-key")
                self.assertEqual(overridden.sources["api_key"], "当前页面")
                self.assertEqual(overridden.base_url, "https://env.example")


class SessionStoreTests(unittest.TestCase):
    def test_session_crud(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = SessionStore(Path(tmp))
            store.save("2026-12-03-21-00-00", [{"role": "user", "content": "你好"}], "小伴", "温柔")
            self.assertEqual(store.list(), ["2026-12-03-21-00-00"])
            data = store.load("2026-12-03-21-00-00")
            self.assertEqual(data["nick_name"], "小伴")
            self.assertEqual(data["messages"][0]["content"], "你好")
            self.assertTrue(store.delete("2026-12-03-21-00-00"))
            self.assertEqual(store.list(), [])

    def test_invalid_session_name_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = SessionStore(Path(tmp))
            with self.assertRaises(ValueError):
                store.load("../secrets")


if __name__ == "__main__":
    unittest.main()
