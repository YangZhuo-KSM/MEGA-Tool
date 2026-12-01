"""Research Q&A workspace and the reading selection dialog."""
from functools import partial

import streamlit as st

from . import qa, qa_api
from .corpus import ROOT
from .qa_footnotes import render_result
from .qa_settings import active_connection, connection_fields, show_connection


def render_qa(data):
    last_result = st.session_state.get('qa_last_result')
    connection = active_connection()
    with st.container(key='qa_panel'):
        if last_result is not None:
            st.title('原典问答')
        if connection is not None:
            with st.container(horizontal=True, horizontal_alignment='right', vertical_alignment='center'):
                st.text(connection.model)
                if st.button('连接模型', icon=':material/tune:', type='tertiary', key='qa_connect'):
                    show_connection()
        if notice := st.session_state.pop('qa_connection_notice', None):
            st.success(notice)
        if last_result is not None:
            render_result(data, last_result)
        with st.container(key='qa_welcome' if last_result is None else 'qa_reply'):
            if last_result is None:
                st.title('跟MEGA-Tool AI聊聊疑惑？', anchor=False, text_alignment='center')
            if st.session_state.pop('qa_clear_draft', False):
                st.session_state['qa_draft'] = ''
            with st.form('qa_form', border=False):
                question = st.text_area('研究问题', max_chars=500, key='qa_draft',
                                        height=80, label_visibility='collapsed',
                                        placeholder='继续追问，或问一个新问题…' if last_result
                                        else '例如，对象化在什么条件下表现为对象的丧失？')
                if connection is None:
                    submitted = st.form_submit_button('连接模型', key='qa_connect', type='primary')
                else:
                    submitted = st.form_submit_button('提问', key='qa_submit', type='primary')
            if submitted:
                if connection is None:
                    show_connection()
                elif question.strip():
                    try:
                        with st.spinner('正在检索语料并核对引文…'):
                            answer = qa.ask(data, question.strip(), partial(qa_api.complete, connection=connection),
                                            previous=last_result)
                    except (ValueError, RuntimeError, OSError) as error:
                        st.error(f'本次提问未完成。{error}')
                    else:
                        st.session_state['qa_last_result'] = answer
                        st.session_state['qa_clear_draft'] = True
                        st.rerun()
                else:
                    st.warning('请先输入研究问题。')


SELECTION_FORM = '''<form popover="auto" class="qa-selection" aria-label="划词问答">
      <div class="selection-heading"><q></q><button type="button" aria-label="关闭划词问答">×</button></div>
      <div class="selection-question"><input aria-label="关于选文的问题" maxlength="500"
        placeholder="这段原文是什么意思？"><button type="submit">提问</button></div></form>'''
SELECTION_JS = (ROOT / 'assets' / 'selection.js').read_text(encoding='utf-8')


def _continue_in_workspace():
    st.session_state.workspace = '原典问答'


@st.dialog('划词问答')
def _show_selection_answer(data, turn):
    st.text(turn['selection']['text'])
    connection = active_connection()
    if connection is None:
        st.markdown('**连接模型**')
        if not connection_fields('selection_connection'):
            return
        connection = active_connection()
    if 'answer' not in turn and 'error' not in turn:
        try:
            with st.spinner('正在核对原文…'):
                turn['answer'] = qa.ask(data, turn['question'], partial(qa_api.complete, connection=connection),
                                        selection=turn['selection'])
        except (ValueError, RuntimeError, OSError) as exc:
            turn['error'] = str(exc)
    if 'error' in turn:
        st.error(turn['error'])
        st.button('重试', on_click=turn.pop, args=('error', None))
        return
    st.session_state.qa_last_result = turn['answer']
    render_result(data, turn['answer'], key_prefix='selection')
    if st.button('在原典问答中继续', on_click=_continue_in_workspace):
        st.rerun()


def render_selection_tool(data):
    component = st.components.v2.component('ask_selected_passage', isolate_styles=False,
                                           html=SELECTION_FORM, js=SELECTION_JS)
    event = component(key='qa_selection', on_request_change=lambda: None)
    if event.request:
        request = event.request
        if (isinstance(request, dict) and isinstance(request.get('selection'), dict)
                and isinstance(request['selection'].get('text'), str)
                and isinstance(request.get('question'), str)):
            _show_selection_answer(data, dict(selection=request['selection'], question=request['question']))
