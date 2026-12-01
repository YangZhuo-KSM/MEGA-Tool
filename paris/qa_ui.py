"""Corpus question form and locally sourced evidence for the page index."""
from html import escape

import streamlit as st

from . import qa, qa_api
from .citations import reference
from .corpus import index
from .reader_ui import request_jump
from .reading import reading_targets


def render_result(data, result):
    st.markdown(f'<h3>{escape(result["question"])}</h3>', unsafe_allow_html=True)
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
            st.markdown(f'<blockquote>{escape(quote)}</blockquote>', unsafe_allow_html=True)
            citation = source['plain'] or source['short']
            if len(source['locations']) > 1:
                citation += '（页码为整段范围）'
            st.caption(citation)
            for note in source['notes']:
                st.caption(note)
            for target in reading_targets(data, unit_id):
                group_id = target['alignment_id']
                key = f'qa_read_{claim_number}_{evidence_number}_{group_id}'
                if st.button('对读这段引文', key=key):
                    request_jump(group_id, unit_id, quote, via=target['via_comparison'])


def render_qa(data):
    last_result = st.session_state.get('qa_last_result')
    with st.expander('原典问答', expanded=bool(last_result), key='qa_panel'):
        if last_result is not None:
            render_result(data, last_result)
        if qa_api.configured():
            if st.session_state.pop('qa_clear_draft', False):
                st.session_state['qa_draft'] = ''
            with st.form('qa_form', border=False):
                mode = '新问题'
                if last_result is not None:
                    mode = st.radio('提问方式', ['新问题', '追问上次答案'],
                                    horizontal=True, key='qa_mode', label_visibility='collapsed')
                question = st.text_area('研究问题', max_chars=500, key='qa_draft',
                                        label_visibility='collapsed' if last_result is not None else 'visible',
                                        placeholder='例如，对象化在什么条件下表现为对象的丧失？')
                st.caption('问题和候选原文将发给 DeepSeek；追问时附上轮问答摘要。')
                submitted = st.form_submit_button('提问', key='qa_submit')
            if submitted:
                if question.strip():
                    previous = last_result if mode == '追问上次答案' else None
                    try:
                        with st.spinner('正在检索语料并核对引文…'):
                            answer = qa.ask(data, question.strip(), qa_api.complete, previous=previous)
                    except (ValueError, RuntimeError, OSError) as error:
                        st.error(f'本次提问未完成。{error}')
                    else:
                        st.session_state['qa_last_result'] = answer
                        st.session_state['qa_clear_draft'] = True
                        st.rerun()
                else:
                    st.warning('请先输入研究问题。')
        else:
            st.info('设置环境变量 DEEPSEEK_API_KEY 并重启即可提问。下方词句检索可离线使用。')
