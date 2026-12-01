"""Research Q&A workspace and the reading selection dialog."""
from html import escape
from functools import partial

import streamlit as st

from . import qa, qa_api
from .citations import reference
from .corpus import ROOT, index
from .qa_settings import active_connection, connection_fields, show_connection
from .reader_ui import request_jump
from .reading import reading_targets


def render_result(data, result, key_prefix='qa'):
    st.markdown(f'<h3>{escape(result["question"])}</h3>', unsafe_allow_html=True)
    if result.get('selection') and key_prefix == 'qa':
        st.text(result['selection']['text'])
    if not result['claims']:
        st.info('未找到足以回答这个问题的原文。可以换个词，或限定到一篇手稿。')
        terms = [term for term in result['terms'] if term != result['question']]
        if terms:
            st.text('已检索：' + ' · '.join(terms))
        return

    units = index(data['units'])
    st.caption('AI 解读')
    for claim_number, claim in enumerate(result['claims']):
        st.markdown(f'<p>{escape(claim["text"])}</p>', unsafe_allow_html=True)
        for evidence_number, evidence in enumerate(claim['evidence']):
            unit_id = evidence['unit_id']
            unit = units[unit_id]
            quote = evidence['quote']
            source = reference(data, unit)
            st.markdown(f'<blockquote data-qa-units="{escape(unit_id)}">{escape(quote)}</blockquote>', unsafe_allow_html=True)
            citation = source['plain'] or source['short']
            if len(source['locations']) > 1:
                citation += '（页码为整段范围）'
            st.caption(citation)
            for note in source['notes']:
                st.caption(note)
            for target in reading_targets(data, unit_id):
                group_id = target['alignment_id']
                key = f'{key_prefix}_read_{claim_number}_{evidence_number}_{group_id}'
                if st.button('对读这段引文', key=key):
                    request_jump(group_id, unit_id, quote, via=target['via_comparison'])


def render_qa(data):
    last_result = st.session_state.get('qa_last_result')
    connection = active_connection()
    with st.container(key='qa_panel'):
        with st.container(horizontal=True, vertical_alignment='center'):
            if st.button('连接模型', icon=':material/tune:', key='qa_connect'):
                show_connection()
            if connection:
                st.text(connection.model)
        if notice := st.session_state.pop('qa_connection_notice', None):
            st.success(notice)
        if last_result is not None:
            render_result(data, last_result)
        if connection is not None:
            if st.session_state.pop('qa_clear_draft', False):
                st.session_state['qa_draft'] = ''
            with st.form('qa_form', border=False):
                question = st.text_area('研究问题', max_chars=500, key='qa_draft',
                                        height=80, label_visibility='collapsed',
                                        placeholder='继续追问，或问一个新问题…' if last_result
                                        else '例如，对象化在什么条件下表现为对象的丧失？')
                submitted = st.form_submit_button('提问', key='qa_submit', type='primary')
            if submitted:
                if question.strip():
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
        else:
            st.caption('连接模型后即可提问。')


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
