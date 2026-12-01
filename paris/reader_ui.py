"""Reading and locator presentation; all research data remains read-only here."""
import html
import json

import streamlit as st

from .annotations import unit_issues, annotated_html
from .citations import reference, reading_page_sources
from .clipboard import copy_button_html
from .corpus import index, aligned_units
from .locator import locate, snippets
from .reading import reading_pages, page_for_alignment, page_units
from .search import find_spans


def source_tools(data, unit, preview, key):
    ref=reference(data,unit)
    if ref['markdown']:
        st.markdown(ref['markdown'])
        st.iframe(copy_button_html(ref['plain']),height=44)
    for note in ref['notes']:
        st.caption(note)
    e=ref['edition']
    if e.get('presentation'):
        st.caption('呈现方式：'+e['presentation'])
    for loc in ref['locations']:
        label=f'第{loc["printed_page"]}页' if unit['language']=='zh' else f'S. {loc["printed_page"]}'
        st.caption(label)
        preview(loc['source_id'],loc['pdf_page'],f'{key}_{loc["pdf_page"]}')
    if len(ref['locations'])>1:
        st.caption('该文本单元跨页；当前索引精度为整个单元，请在这些原页中核对命中字句。')


def request_jump(alignment_id, unit_id=None, query='', via=None, case=False, word=False):
    st.session_state['reading_jump']=dict(alignment_id=alignment_id,unit_id=unit_id,
                                        query=query,via=via,case=case,word=word)
    st.rerun()


def consume_jump(data):
    """Call before widgets are constructed, including the workspace selector."""
    if 'jump_alignment' in st.session_state:  # advanced page lookup compatibility
        st.session_state['reading_jump']=dict(alignment_id=st.session_state.pop('jump_alignment'))
    jump=st.session_state.pop('reading_jump',None)
    if jump:
        page=page_for_alignment(data,jump['alignment_id'])
        st.session_state.update(workspace='德中对读',section_id=page['section_id'],
            reading_page=page['id'],reader_query='',reader_issues_only=False,
            continuous_reading=False,reading_focus=jump)


def reading_unit(data, unit, query, case, word, preview, key, focused=False):
    issues=unit_issues(data,unit['id'])
    marked=annotated_html(unit['text'],find_spans(unit['text'],query,case,word),issues)
    st.caption(reference(data,unit)['short'])
    st.markdown(f'<div class="reader-text {"focused-text" if focused else ""}" data-qa-units="{html.escape(unit["id"])}" lang="{unit["language"]}">{marked}</div>',unsafe_allow_html=True)
    for issue in issues:
        if issue['kind']=='semantic_doubt':
            st.warning(f'语义存疑 · 按底本照录：{issue["current_reading"]}。{issue["note"]}',icon=':material/edit_note:')
        else:
            st.warning(f'转录疑点：{issue["note"]} 当前：{issue["current_reading"]}；核对意见：{issue["reported_reading"]}',icon=':material/edit_note:')
    with st.expander('引用与原页',icon=':material/format_quote:'):
        source_tools(data,unit,preview,key)
        st.caption('文本记录：'+unit['id'])
        st.caption('文字经 AI 对照扫描页校订，仍可复核。' if unit.get('proofread_status')=='scan_checked_ai' else '文字尚待扫描页校订。')
        st.write(unit.get('transcription_note',''))


def render_reader(data, reviews, preview):
    if reviews is not None:
        from .dev_ui import render_reader_badge, reader_review_details

    sections=index(data['sections'])
    units=index(data['units'])
    groups=index(data['alignments'])
    section_id=st.sidebar.selectbox('研究专题',list(sections),key='section_id',format_func=lambda k:'穆勒评注' if k=='mill' else sections[k]['title'])
    page_controls=st.sidebar.container(key='page_controls')
    query=st.sidebar.text_input('查找本专题词句',key='reader_query',placeholder='Arbeit / 劳动',icon=':material/search:')
    active_filters=sum(bool(st.session_state.get(key)) for key in ('reader_case','reader_word','reader_issues_only'))
    filter_label=f'筛选条件（{active_filters} 项启用）' if active_filters else '筛选条件'
    with st.sidebar.expander(filter_label, key='reader_filters'):
        case=st.checkbox('区分大小写',False,key='reader_case')
        word=st.checkbox('完整词匹配（德文）',False,key='reader_word')
        issues_only=st.checkbox('仅看有转录标注的阅读页',False,key='reader_issues_only')
    with st.sidebar.expander('专题收录范围',key='section_coverage'):
        st.write(sections[section_id]['coverage'])
    pages=reading_pages(data,section_id)
    candidates=[]
    for page in pages:
        ids=[uid for aid in page['alignment_ids'] for uid in groups[aid]['de_ids']+groups[aid]['zh_ids']]
        matches=not query.strip() or any(find_spans(units[uid]['text'],query,case,word and units[uid]['language']=='de') for uid in ids)
        if matches and (not issues_only or any(unit_issues(data,uid) for uid in ids)):
            candidates.append(page)
    if not candidates:
        st.info('当前专题的已收录文本中没有命中。可缩短词语，或关闭完整词匹配、转录标注筛选。')
        return
    ids=[p['id'] for p in candidates]
    page_index={p['id']:p for p in pages}
    if st.session_state.get('reading_page') not in ids:
        st.session_state['reading_page']=ids[0]
    selected=page_controls.selectbox('阅读页',ids,key='reading_page',
        format_func=lambda k:f'阅读页 {page_index[k]["number"]} · {len(page_index[k]["alignment_ids"])}组对照',
        help='阅读页是本专题的界面分页。筛选保留页内上下文和原页号。引用请使用印刷页码。')
    continuous=page_controls.toggle('连续浏览本专题',key='continuous_reading',help='从所选阅读页开始。')
    page=page_index[selected]
    position=ids.index(selected)
    def turn(delta):
        st.session_state['reading_page']=ids[position+delta]
        st.session_state.pop('reading_focus',None)
    nav=st.container(horizontal=True,vertical_alignment='center',gap='small')
    nav.button('上一页',key='reading_prev',shortcut='Left',disabled=position==0,on_click=turn,args=(-1,))
    nav.button('下一页',key='reading_next',shortcut='Right',disabled=position==len(ids)-1,on_click=turn,args=(1,))
    nav.caption(f'{sections[section_id]["title"]} · 阅读页 {page["number"]} / {len(pages)}')
    focus=st.session_state.get('reading_focus',{})
    if focus.get('alignment_id') in page['alignment_ids']:
        st.info('已定位：'+groups[focus['alignment_id']]['label'])
        if focus.get('via'):
            st.caption('通过已有版本比较关系跳到主读位置；该版本比较关系仍待研究者复核。下面保留本次命中的版本文本。')
            with st.expander('检索命中的比较版本',expanded=True):
                u=units[focus['unit_id']]
                reading_unit(data,u,focus.get('query',''),focus.get('case',False),focus.get('word',False),preview,'bridge_'+u['id'],True)
    shown=candidates[position:] if continuous else [page]
    for current in shown:
        if continuous:
            st.subheader(f'阅读页 {current["number"]}')
        source_row=st.container(key=f'page_sources_{current["id"]}')
        for col,language,title in zip(source_row.columns(2,gap='large'),['de','zh'],['德文原文','中文译文']):
            with col:
                sources='；'.join(reading_page_sources(data,page_units(data,current,language))) or '来源页待定位'
                st.markdown(f'**{title}**　:small[{sources}]')
        for aid in current['alignment_ids']:
            group=groups[aid]
            focused=focus.get('alignment_id')==aid
            head=st.container(horizontal=True,vertical_alignment='center',key=f'grouphead_{aid}')
            head.markdown(f'<div class="group-heading {"focus-heading" if focused else ""}">{html.escape(group["label"])}</div>',unsafe_allow_html=True)
            if reviews is not None:
                review=render_reader_badge(head,data,group,reviews)
            de,zh=aligned_units(data,group)
            for col,items in zip(st.columns(2,gap='large'),[de,zh]):
                with col:
                    if not items: st.info('该段对应中文尚未收录。')
                    for unit in items:
                        q=query or (focus.get('query','') if focused else '')
                        c=case if query else focus.get('case',False)
                        w=word if query else focus.get('word',False)
                        reading_unit(data,unit,q,c,w and unit['language']=='de',preview,
                                     f'read_{aid}_{unit["id"]}',focused)
            if len(de)>1 or len(zh)>1:
                st.caption(f'本组对应 {len(de)} 个德文单元 / {len(zh)} 个中文单元。')
            with st.expander('本组记录 · '+aid,icon=':material/data_object:'):
                export=dict(alignment=group,de=de,zh=zh,
                    editorial_issues=[i for u in de+zh for i in unit_issues(data,u['id'])])
                if reviews is not None:
                    export.update(reader_review_details(*review))
                st.download_button('导出本组文本与来源',json.dumps(export,ensure_ascii=False,indent=2),
                    file_name=f'{aid}.json',mime='application/json',key='export_'+aid)
    if not continuous:
        bottom=st.container(horizontal=True,vertical_alignment='center',gap='small')
        bottom.button('上一页',key='reading_prev_bottom',disabled=position==0,on_click=turn,args=(-1,))
        bottom.button('下一页',key='reading_next_bottom',disabled=position==len(ids)-1,on_click=turn,args=(1,))
        bottom.caption(f'阅读页 {page["number"]} / {len(pages)}')


def render_locator(data, preview):
    query=st.text_area('检索德文或中文词句',key='locator_query',height=90,
        help='包括比较版本。结果按文本单元定位，跨页单元列出涉及的全部印刷页。')
    from .citations import BIBLIOGRAPHY
    filters=st.container(horizontal=True,vertical_alignment='bottom')
    sid=filters.selectbox('限定来源',['all']+[s['id'] for s in data['sources']],key='locator_source',
                    format_func=lambda k:'全部来源' if k=='all' else BIBLIOGRAPHY[k]['short_title'])
    case=filters.checkbox('区分大小写',key='locator_case')
    word=filters.checkbox('仅完整德文词',key='locator_word')
    if not query.strip():
        return
    # Whole-word boundaries are useful for German; Chinese words have no spaces.
    hits=locate(data,query,None if sid=='all' else sid,case,word)
    st.caption(f'{len(hits)} 个候选文本单元 · {sum(h["count"] for h in hits)} 处命中')
    if not hits: st.info('当前已收录语料中没有命中。可尝试较短片段或检查底本拼写。')
    sig=(query,sid,case,word)
    if st.session_state.get('locator_sig')!=sig:
        st.session_state['locator_sig']=sig
        st.session_state['locator_page']=1
    page_size=20
    num_pages=max(1,(len(hits)+page_size-1)//page_size)
    current=st.pagination(num_pages,key='locator_page') if num_pages>1 else 1
    for hit in hits[(current-1)*page_size:current*page_size]:
        unit=hit['unit']
        with st.container(key=f'locator_hit_{unit["id"]}'):
            st.markdown('### '+hit['reference']['short'])
            st.caption(f'{unit["label"]} · {hit["count"]} 处命中')
            for snippet in snippets(unit['text'],hit['spans']):
                st.markdown(f'<div class="result-context" data-qa-units="{html.escape(unit["id"])}">{snippet}</div>',unsafe_allow_html=True)
            if any(t['via_comparison'] for t in hit['targets']):
                st.caption('此结果属于比较版本，入口依据已有、待复核的版本比较关系。')
            jumps=st.container(horizontal=True)
            for target in hit['targets']:
                label=('跳到对应主读位置' if target['via_comparison'] else '跳转到对读位置')+f' · 阅读页 {target["page"]["number"]}'
                if jumps.button(label,key=f'locate_{unit["id"]}_{target["alignment_id"]}'):
                    request_jump(target['alignment_id'],unit['id'],query,target['via_comparison'],case,word)
            if not hit['targets']:
                st.caption('此文本尚未建立德中对应，暂无阅读页入口。')
            with st.expander('引用与原页',icon=':material/format_quote:'):
                source_tools(data,unit,preview,'result_'+unit['id'])
                st.caption('文本记录：'+unit['id'])
