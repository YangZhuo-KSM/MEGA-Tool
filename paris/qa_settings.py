"""Session-level model selection and the connection form."""
from hashlib import sha256

import streamlit as st

from . import qa_api, qa_vault

CUSTOM = '自定义（OpenAI 兼容）'
PROVIDERS = {
    'DeepSeek': qa_api.DEEPSEEK_URL,
    'OpenAI': 'https://api.openai.com/v1/chat/completions',
    'Google Gemini': 'https://generativelanguage.googleapis.com/v1beta/openai/chat/completions',
}


def _local_app():
    # A shared deployment must never inherit the server owner's credentials.
    return st.get_option('server.address') in ('localhost', '127.0.0.1', '::1')


def active_connection():
    state = st.session_state
    if 'qa_connection' not in state:
        saved = None
        if _local_app():
            try:
                saved = qa_vault.load()
            except (OSError, ValueError) as exc:
                state.qa_vault_error = str(exc)
            state.qa_connection = saved or qa_api.environment_connection()
        else:
            state.qa_connection = None
        state.qa_saved_connection = saved
    return state.qa_connection


def _choose_model(prefix, endpoint, key, preferred):
    if not endpoint or not key:
        st.selectbox('模型', [], placeholder='填写 API Key 后自动读取', disabled=True, key=prefix + '_empty')
        return ''
    scope = (endpoint, sha256(key.encode()).digest())
    state = st.session_state
    if scope != state.get('qa_catalog_scope'):
        state.qa_catalog_version = state.get('qa_catalog_version', 0) + 1
        try:
            with st.spinner('正在读取可用模型…'):
                names = qa_api.list_models(endpoint, key)
            error = '' if names else '服务商返回了空的模型列表。'
        except (OSError, ValueError) as exc:
            names, error = [], str(exc)
        state.qa_catalog_scope = scope
        state.qa_catalog = (names, error)
    names, error = state.qa_catalog
    widget_key = f'{prefix}_model_{state.qa_catalog_version}'
    if names:
        return st.selectbox('模型', names, index=names.index(preferred) if preferred in names else 0,
                            accept_new_options=True, key=widget_key)
    st.warning(error)
    st.button('重新获取模型', key=prefix + '_reload', on_click=state.pop, args=('qa_catalog_scope', None))
    return st.text_input('手动输入模型名', value=preferred, key=widget_key + '_manual')


def connection_fields(prefix):
    """Return True when a model is applied, False when forgotten, else None."""
    current = active_connection()
    state = st.session_state
    local = _local_app()
    saved = state.qa_saved_connection
    providers = [*PROVIDERS, CUSTOM]
    initial = next((name for name, url in PROVIDERS.items() if current and current.endpoint == url),
                   CUSTOM if current else 'DeepSeek')
    key_field = prefix + '_secret'

    def change_destination():
        state.pop(key_field, None)
        state.pop(prefix + '_remember', None)

    provider = st.selectbox('服务商', providers, index=providers.index(initial),
                            key=prefix + '_provider', on_change=change_destination)
    if provider == CUSTOM:
        address = st.text_input('API 地址', value=current.endpoint if current and initial == CUSTOM else '',
                                placeholder='https://…/v1', key=prefix + '_address',
                                on_change=change_destination)
    else:
        address = PROVIDERS[provider]
    address_error = ''
    try:
        endpoint = qa_api.chat_url(address)
    except ValueError as exc:
        endpoint = None
        address_error = str(exc)
    if address and address_error:
        st.error(address_error)
    saved_endpoint = saved is not None and endpoint == saved.endpoint
    key_source = None
    key_hint = '输入此服务的 API Key'
    if current is not None and endpoint == current.endpoint:
        key_source, key_hint = current, '留空沿用当前地址的 Key'
    elif saved_endpoint:
        key_source, key_hint = saved, '留空使用本机已记住的 Key'
    elif provider == 'DeepSeek' and local:
        key_source = qa_api.environment_connection()
        if key_source:
            key_hint = '留空使用本机环境变量中的 Key'
    typed_key = st.text_input('API Key', type='password', autocomplete='off', key=key_field,
                              placeholder=key_hint)
    key = typed_key.strip() or (key_source.key if key_source else '')
    preferred = key_source.model if key_source else qa_api.DEFAULT_MODEL if provider == 'DeepSeek' else ''
    model = _choose_model(prefix, endpoint, key, preferred)
    remember = st.checkbox('在本机记住', value=saved_endpoint, disabled=not local, key=prefix + '_remember',
                           help='勾选后点「使用此模型」，密钥会存入系统凭据库。' if local
                           else '共享部署仅支持本次会话。')
    if state.get('qa_vault_error'):
        st.caption(state.qa_vault_error)
    with st.container(horizontal=True):
        test = st.button('测试连接', disabled=not model, key=prefix + '_test')
        apply = st.button('使用此模型', disabled=not model, type='primary', key=prefix + '_apply')
    if test or apply:
        try:
            connection = qa_api.Connection.from_fields(address, model, key)
            if test:
                with st.spinner('正在测试模型…'):
                    qa_api.probe(connection)
                st.success('连接成功，模型已按要求返回 JSON。')
            else:
                if remember and local:
                    qa_vault.save(connection)
                    state.qa_saved_connection = connection
                elif saved_endpoint:
                    qa_vault.forget()
                    state.qa_saved_connection = None
                state.qa_connection = connection
                state.pop('qa_vault_error', None)
                return True
        except (ValueError, OSError) as exc:
            st.error(str(exc))
    if local and (saved or state.get('qa_vault_error')):
        if st.button('忘记本机连接', key=prefix + '_forget'):
            try:
                qa_vault.forget()
            except OSError as exc:
                st.error(str(exc))
            else:
                if current == saved:
                    state.qa_connection = qa_api.environment_connection()
                state.qa_saved_connection = None
                state.pop('qa_vault_error', None)
                return False
    return None


@st.dialog('连接模型')
def show_connection():
    applied = connection_fields('model_dialog')
    if applied is not None:
        st.session_state.qa_connection_notice = '已使用所选模型。' if applied else '已忘记本机保存的连接。'
        st.rerun()
