"""Inline references and their bilingual source passages in a research answer."""
from html import escape

import streamlit as st

from .annotations import annotated_html, unit_issues
from .citations import reference
from .corpus import index
from .reader_ui import request_jump
from .reading import reading_targets
from .search import find_spans


def _passage(data, unit, quote=''):
    st.caption(reference(data, unit)['short'])
    spans = find_spans(unit['text'], quote, case_sensitive=True) if quote else []
    text = annotated_html(unit['text'], spans, unit_issues(data, unit['id']))
    st.markdown(f'<div class="reader-text" lang="{escape(unit["language"])}" '
                f'data-qa-units="{escape(unit["id"])}">{text}</div>', unsafe_allow_html=True)


def _parallel_text(data, units, groups, uid, quote, button_key):
    targets = reading_targets(data, uid)
    if not targets or targets[0]['via_comparison']:
        _passage(data, units[uid], quote)
        if targets:
            st.caption('以下主读段落根据已有版本比较关系定位，仍待复核。')
        else:
            st.caption('此文本尚无已记录的德中对应。')
    for target in targets:
        group = groups[target['alignment_id']]
        for column, ids in zip(st.columns(2), (group['de_ids'], group['zh_ids'])):
            with column:
                for unit_id in ids:
                    _passage(data, units[unit_id], quote if unit_id == uid else '')
        if st.button('进入德中对读', key=f'{button_key}_{group["id"]}', type='tertiary'):
            request_jump(group['id'], uid, quote, via=target['via_comparison'])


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

    st.caption('AI 解读')
    notes = {}
    for claim_index, claim in enumerate(result['claims']):
        parts = [escape(claim['text'])]
        for evidence_index, evidence in enumerate(claim['evidence']):
            uid, quote = evidence['unit_id'], evidence['quote']
            key = (uid, quote)
            if key not in notes:
                # Answer validation permits at most twelve distinct citations.
                notes[key] = (len(notes) + 1, f'{key_prefix}_read_{claim_index}_{evidence_index}')
            number, _ = notes[key]
            symbol = chr(ord('①') + number - 1)
            parts.append(f'<q><span data-qa-units="{escape(uid)}">{escape(quote)}</span></q>'
                         f'<sup><a class="qa-note-ref" href="#{key_prefix}-note-{number}" '
                         f'aria-label="脚注 {number}">{symbol}</a></sup>')
        st.markdown('<p class="qa-cited-claim">' + ' '.join(parts) + '</p>', unsafe_allow_html=True)

    units, groups = index(data['units']), index(data['alignments'])
    st.markdown('<h4 class="qa-footnote-title">引文出处</h4>', unsafe_allow_html=True)
    for (uid, quote), (number, button_key) in notes.items():
        source = reference(data, units[uid])
        citation = source['plain'] or source['short']
        if len(source['locations']) > 1:
            citation += '（页码为整段范围）'
        details = ' '.join(escape(note) for note in source['notes'])
        symbol = chr(ord('①') + number - 1)
        with st.container(horizontal=True, gap='xsmall', vertical_alignment='top',
                          key=f'{key_prefix}_footnote_row_{number}'):
            st.markdown(f'<div id="{key_prefix}-note-{number}" class="qa-footnote-entry" tabindex="-1">'
                        f'{symbol} {escape(citation)} {details}</div>',
                        unsafe_allow_html=True, width='content')
            with st.expander('展开原文对读', key=f'{key_prefix}_source_{number}', type='compact'):
                _parallel_text(data, units, groups, uid, quote, button_key)
