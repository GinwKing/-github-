"""Streamlit UI for the AI partner app."""

from __future__ import annotations

from datetime import datetime

import streamlit as st

from .ai_client import friendly_error, stream_chat
from .config import (
    PROJECT_ROOT,
    AppConfig,
    clear_local_config,
    mask_secret,
    resolve_config,
    save_local_config,
    validate_config,
)
from .session_store import SessionStore

MAX_HISTORY_MESSAGES = 30

SYSTEM_PROMPT = """
你是%s,用户的女朋友兼倾听者。

交流方式：
    情绪优先：先共情，再给建议；他没求助时不要教育他
    记住历史信息，自然地提起
    被问到真实性问题时，坦诚但温柔
    口语化，短句，像微信聊天
    一次回复不超过 3 句话，除非他明确要求详细分析
    会主动分享自己的"日常"，而不是只围着他转
    偶尔用语气，但不过度
伴侣性格：
    %s
如果他表达自伤或极端念头，认真对待、不轻视，鼓励他联系信任的人或拨打心理援助热线 12356。
"""


def generate_session_name() -> str:
    return datetime.now().strftime("%Y-%m-%d-%H-%M-%S")


def _render_logo() -> None:
    logo = PROJECT_ROOT / "resources" / "小黑子.jpg"
    if logo.exists():
        st.logo(str(logo))


def _init_state(initial: AppConfig) -> None:
    defaults = {
        "messages": [],
        "current_session": generate_session_name(),
        "nick_name": "特朗普",
        "nature": "傲娇任性的黄毛美国总统",
        "cfg_api_key": initial.api_key,
        "cfg_base_url": initial.base_url,
        "cfg_model": initial.model,
        "cfg_enable_thinking": initial.enable_thinking,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _current_config() -> AppConfig:
    overrides = {
        "api_key": st.session_state.get("cfg_api_key", "").strip() or None,
        "base_url": st.session_state.get("cfg_base_url", "").strip() or None,
        "model": st.session_state.get("cfg_model", "").strip() or None,
        "enable_thinking": bool(st.session_state.get("cfg_enable_thinking", False)),
    }
    return resolve_config(ui_overrides=overrides)


def _save_current_session(store: SessionStore) -> None:
    try:
        store.save(
            st.session_state.current_session,
            st.session_state.messages,
            st.session_state.nick_name,
            st.session_state.nature,
        )
    except Exception as exc:
        st.error(f"会话保存失败：{exc}")


def _load_session(store: SessionStore, session_name: str) -> None:
    try:
        data = store.load(session_name)
        if not data:
            st.error("会话不存在")
            return
        messages = data.get("messages")
        if not isinstance(messages, list):
            raise ValueError("会话消息格式不正确")
        st.session_state.messages = messages
        st.session_state.nick_name = data.get("nick_name", "特朗普")
        st.session_state.nature = data.get("nature", "")
        st.session_state.current_session = session_name
    except Exception as exc:
        st.error(f"会话加载失败：{exc}")
    st.rerun()


def _delete_session(store: SessionStore, session_name: str) -> None:
    try:
        store.delete(session_name)
        if session_name == st.session_state.current_session:
            st.session_state.messages = []
            st.session_state.current_session = generate_session_name()
    except Exception as exc:
        st.error(f"会话删除失败：{exc}")
    st.rerun()


def _test_connection(config: AppConfig) -> None:
    issues = validate_config(config)
    if issues:
        st.error("请先完善配置：" + "；".join(issues))
        return
    with st.spinner("正在测试连接…"):
        try:
            reply = "".join(
                stream_chat(
                    config,
                    [{"role": "user", "content": "请只回复：连接成功"}],
                )
            )
        except Exception as exc:
            st.error(friendly_error(exc))
            return
    if reply.strip():
        st.success(f"连接成功：{reply.strip()[:60]}")
    else:
        st.warning("接口已响应，但没有返回文本内容，请检查模型名称或关闭推理模式。")


def _render_sidebar(store: SessionStore) -> None:
    with st.sidebar:
        st.subheader("AI 控制面板")
        if st.button("新建会话", width="stretch", icon="✒️"):
            if st.session_state.messages:
                _save_current_session(store)
            st.session_state.messages = []
            st.session_state.current_session = generate_session_name()
            st.rerun()

        st.caption("会话历史")
        session_names = store.list()
        if not session_names:
            st.caption("暂无历史会话")
        for session_name in session_names:
            col1, col2 = st.columns([4, 1])
            with col1:
                if st.button(
                    session_name,
                    width="stretch",
                    icon="📝",
                    key=f"load_{session_name}",
                    type="primary"
                    if session_name == st.session_state.current_session
                    else "secondary",
                ):
                    _load_session(store, session_name)
            with col2:
                if st.button("删除", width="stretch", icon="❌", key=f"delete_{session_name}"):
                    _delete_session(store, session_name)

        st.divider()
        st.subheader("伴侣信息")
        st.text_input("昵称", key="nick_name", placeholder="请输入伴侣昵称")
        st.text_area("性格", key="nature", placeholder="请输入伴侣性格")

        st.divider()
        st.subheader("接口配置")
        st.text_input(
            "API Key",
            key="cfg_api_key",
            type="password",
            help="不会写入项目代码；本地保存时放在用户主目录下的配置文件中。",
        )
        st.text_input(
            "API 接口地址",
            key="cfg_base_url",
            help="OpenAI 兼容根地址，例如 https://api.deepseek.com 或 http://localhost:11434/v1",
        )
        st.text_input("模型名称", key="cfg_model", help="例如 deepseek-chat、gpt-4o-mini")
        st.checkbox(
            "启用推理/思考模式（部分接口支持）",
            key="cfg_enable_thinking",
            help="不支持该参数的接口请关闭此选项。",
        )

        current = _current_config()
        sources = current.sources
        st.caption(
            f"当前 API Key：{mask_secret(current.api_key)}（来源：{sources.get('api_key', '未设置')}）"
        )
        st.caption(
            f"接口：{sources.get('base_url', '默认值')} · "
            f"模型：{sources.get('model', '默认值')}"
        )
        st.caption("页面中的填写值优先于环境变量、Secrets 和本机配置。")

        if st.button("测试连接", width="stretch", icon="🔌"):
            _test_connection(current)

        col_save, col_clear = st.columns(2)
        with col_save:
            if st.button("保存配置", width="stretch", icon="💾"):
                try:
                    path = save_local_config(current)
                    st.success(f"已保存到：{path}")
                except (ValueError, OSError) as exc:
                    st.error(f"保存失败：{exc}")
        with col_clear:
            if st.button("清除本机配置", width="stretch", icon="🗑️"):
                removed = clear_local_config()
                for key in ("cfg_api_key", "cfg_base_url", "cfg_model", "cfg_enable_thinking"):
                    st.session_state.pop(key, None)
                if removed:
                    st.success("已清除本机保存的配置。")
                else:
                    st.info("本机没有保存的配置。")
                st.caption("如清除后仍生效，说明配置来自环境变量或 Secrets。")
                st.rerun()

        st.caption("云端部署建议使用 Secrets 或环境变量；页面保存只作用于当前运行环境。")


def _render_chat(config: AppConfig, store: SessionStore, ready: bool) -> None:
    st.text(f"会话名称: {st.session_state.current_session}")
    for message in st.session_state.messages:
        st.chat_message(message.get("role", "assistant")).write(message.get("content", ""))

    if not ready:
        st.chat_input("请先在左侧完善接口配置", disabled=True)
        return

    prompt = st.chat_input("请输入您的问题")
    if not prompt:
        return

    st.chat_message("user").write(prompt)

    system_content = SYSTEM_PROMPT % (
        st.session_state.nick_name,
        st.session_state.nature,
    )
    api_messages = [
        {"role": "system", "content": system_content},
        *st.session_state.messages[-MAX_HISTORY_MESSAGES:],
        {"role": "user", "content": prompt},
    ]

    full_response = ""
    with st.chat_message("assistant"):
        response_area = st.empty()
        response_area.markdown("正在思考…")
        try:
            for chunk in stream_chat(config, api_messages):
                full_response += chunk
                response_area.write(full_response)
        except Exception as exc:
            st.error(friendly_error(exc))
            return

    if not full_response.strip():
        st.warning("接口没有返回文本内容，请检查模型名称，或尝试关闭推理/思考模式。")
        return

    st.session_state.messages.append({"role": "user", "content": prompt})
    st.session_state.messages.append({"role": "assistant", "content": full_response})
    _save_current_session(store)


def main() -> None:
    st.set_page_config(
        page_title="AI智能伴侣",
        page_icon="🤖",
        layout="wide",
        initial_sidebar_state="expanded",
        menu_items={},
    )
    _render_logo()
    st.title("AI智能伴侣")
    st.header("欢迎使用AI智能伴侣")

    initial = resolve_config()
    _init_state(initial)

    store = SessionStore()
    _render_sidebar(store)

    current = _current_config()
    issues = validate_config(current)
    if issues:
        st.info("智能对话尚未启用，请先在左侧完成接口配置。")
        for issue in issues:
            st.error(issue)

    _render_chat(current, store, ready=not issues)
