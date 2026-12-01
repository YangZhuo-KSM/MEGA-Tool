"""Run: python -m streamlit run app.py --server.address 127.0.0.1"""
import json
from html import escape
from pathlib import Path

import streamlit as st

from paris import __version__
from paris.corpus import load_corpus,index
from paris.search import find_spans
from paris.pages import lookup_pages,units_on_page,render_page,missing_pages,page_label,alignments_on_page
from paris.compare import compare_texts,diff_html
from paris.edition import developer_mode
from paris.annotations import unit_issues,annotated_html
from paris.citations import reference
from paris.reader_ui import render_reader,render_locator,consume_jump,source_tools
from paris.research_ui import render_statistics
from paris.qa_ui import render_qa, render_selection_tool

is_developer=developer_mode()
if is_developer:
    from paris import dev_ui
    from paris.reviews import load_reviews

try:
    data=load_corpus()
    reviews=load_reviews() if is_developer else None
except (ValueError,OSError,KeyError) as exc:
    st.error(f'研究数据读取失败：{exc}')
    st.stop()

units=index(data['units'])
editions=index(data['editions'])
sources=index(data['sources'])


def citation(unit):
    return reference(data,unit)['short']


def preview(source_id,pdf_page,key):
    state_key=f'preview_open_{key}'
    opened=st.session_state.get(state_key,False)
    if st.button('收起这一原页' if opened else '查看原页',key=key):
        st.session_state[state_key]=not opened
        st.rerun()
    if st.session_state.get(state_key,False):
        try:
            st.image(render_page(sources[source_id],pdf_page),caption=editions.get(source_id,{}).get('short_title',source_id)+' · '+('；'.join(page_label(p) for p in lookup_pages(data,source_id,pdf_page,'pdf_page')) or '印刷页未定位'),width='stretch')
        except (OSError,ValueError,ImportError) as exc:
            st.info(str(exc))


def show_unit(unit,query='',case=False,word=False,prefix='read'):
    st.caption(citation(unit))
    issues=unit_issues(data,unit['id'])
    marked=annotated_html(unit['text'],find_spans(unit['text'],query,case,word),issues)
    st.markdown(f'<div class="reading" data-qa-units="{escape(unit["id"])}" lang="{unit["language"]}">{marked}</div>',unsafe_allow_html=True)
    proof_label='文字已由 AI 对照扫描页校订，待研究者复核' if unit.get('proofread_status')=='scan_checked_ai' else '文字尚待扫描页校订'
    st.caption(f'{unit["id"]} · {proof_label}')
    for issue in issues:
        if issue['kind']=='semantic_doubt':
            st.warning(f'语义存疑 · 按底本照录：{issue["current_reading"]}。{issue["note"]}')
            st.caption('虚线标出编者的照录说明。')
        else:
            st.warning(f'转录疑点：{issue["note"]} 当前：{issue["current_reading"]}；核对意见：{issue["reported_reading"]}')
    with st.expander('原页与转录说明'):
        st.write(unit['transcription_note'])
        source_tools(data,unit,preview,f'{prefix}_{unit["id"]}')


consume_jump(data)
WORKSPACE_ICONS={'德中对读':':material/menu_book:','页码索引':':material/find_in_page:','版本比较':':material/compare:','术语分布':':material/bar_chart:','原典问答':':material/forum:'}
if is_developer:
    WORKSPACE_ICONS.update(dev_ui.WORKSPACE_ICONS)
if 'workspace' in st.session_state and st.session_state.workspace not in WORKSPACE_ICONS:
    st.session_state.workspace='德中对读'
st.sidebar.html(
    '<div class="binding-title">'
    '<span class="edition-pair" aria-hidden="true"><i></i><i></i></span>'
    '<div><div class="binding-name" aria-label="Mega2">Mega<sup>2</sup></div>'
    '<div class="binding-subtitle">马克思恩格斯著作</div></div></div>'
)
mode=st.sidebar.radio('工作区',list(WORKSPACE_ICONS),key='workspace',label_visibility='collapsed',width='stretch',
                      format_func=lambda label:f'{WORKSPACE_ICONS[label]} {label}')
st.set_page_config(page_title=f'{mode} · Mega2',page_icon=':material/menu_book:',layout='wide')
st.html(Path(__file__).resolve().parent/'assets'/'reader.css')
st.html(Path(__file__).resolve().parent/'assets'/'binding.css')
if mode != '原典问答':
    st.title(mode)
if is_developer:
    verified=dev_ui.render_sidebar_metrics(data,reviews)

if mode=='德中对读':
    render_reader(data,reviews,preview)

elif mode=='页码索引':
    render_locator(data,preview)
    if st.toggle('高级页码核验（含 PDF 页序）',key='advanced_pages'):
        st.caption('页码按已核对的原件逐页匹配。更换原件后需重新核对。')
        sid=st.selectbox('来源文件',list(sources),key='mapping_source',format_func=lambda k:editions[k]['short_title'])
        kind=st.radio('已知的是',['印刷页','PDF页序'],key='mapping_kind',horizontal=True)
        value=st.text_input('输入页码',key='mapping_value',placeholder='例如 364；前言可用罗马数字或带星号页码')
        if value.strip():
            found=lookup_pages(data,sid,value,'printed_page' if kind=='印刷页' else 'pdf_page')
            absent=missing_pages(data,sid,value) if kind=='印刷页' else []
            for missing in absent:
                st.warning(f'已确认缺页：印刷页 {missing["printed_page"]}。{missing["note"]} 无可用PDF页序，不能预览。')
                st.caption('缺页依据：'+missing['evidence'])
            if not found and not absent:
                st.info('该页尚无已核对的映射。请保留印刷页与PDF页序的区别，不使用估算偏移。')
            for loc in found:
                st.success(f'印刷页 {page_label(loc)} ↔ PDF 第 {loc["pdf_page"]} 页')
                if loc.get('note'): st.caption(loc['note'])
                for u in units_on_page(data,sid,loc['pdf_page']):
                    st.write(f'{u["id"]} · {u["label"]}')
                for a in alignments_on_page(data,sid,loc['pdf_page']):
                    if st.button('打开对读：'+a['label'],key=f'jump_{loc["pdf_page"]}_{a["id"]}'):
                        st.session_state['jump_alignment']=a['id']
                        st.rerun()
                preview(sid,loc['pdf_page'],f'index_{sid}_{loc["pdf_page"]}')
        with st.expander('查看当前来源全部映射'):
            rows=[{'印刷页':page_label(p),'PDF页序':p['pdf_page'],'页类型':p.get('page_kind','正文'),'核对':p.get('status','未记录'),'说明':p.get('note','')} for p in data['page_map'] if p['source_id']==sid]
            st.dataframe(rows,hide_index=True)
            st.download_button('导出当前来源页码表',json.dumps({'source':sources[sid],'page_map':[p for p in data['page_map'] if p['source_id']==sid],'missing_pages':[p for p in data.get('missing_pages',[]) if p['source_id']==sid]},ensure_ascii=False,indent=2),file_name=f'{sid}-pages.json',mime='application/json')
        with st.expander('按PDF页序浏览原文件'):
            st.caption('可查看未建索引的PDF页。浏览不会自动认定印刷页码，也不会新增映射。')
            browse_page=st.number_input('PDF页序（从1开始）',min_value=1,max_value=sources[sid]['pdf_page_count'],value=1,step=1,key=f'browse_{sid}')
            mapped=lookup_pages(data,sid,browse_page,'pdf_page')
            if mapped: st.caption('已记录印刷页：'+'；'.join(page_label(p) for p in mapped))
            else: st.caption('该PDF页尚未建立印刷页映射。')
            preview(sid,browse_page,f'browse_preview_{sid}_{browse_page}')
    

elif mode=='版本比较':
    if not data['comparisons']:
        st.info('尚无可供比较的同语种文本。')
    else:
        comparisons=index(data['comparisons'])
        cid=st.selectbox('比较位置',list(comparisons),format_func=lambda k:comparisons[k]['label'])
        c=comparisons[cid]
        l=[units[i] for i in c['left_ids']]
        r=[units[i] for i in c['right_ids']]
        changes=compare_texts('\n\n'.join(u['text'] for u in l),'\n\n'.join(u['text'] for u in r),l[0]['language'])
        if any(p['kind']!='equal' for p in changes):
            left_title=editions[l[0]['edition_id']]['short_title']
            right_title=editions[r[0]['edition_id']]['short_title']
            st.caption(f'删除线标出{left_title}独有的文字，下划线标出{right_title}独有的文字。')
        else:
            st.write('这组转录文本相同。')
        with st.expander('版本与校勘说明'):
            st.write(c['note'])
        for col,side,group in zip(st.columns(2,gap='large'),['left','right'],[l,r]):
            with col:
                st.markdown(f'### {editions[group[0]["edition_id"]]["short_title"]}')
                for u in group:
                    st.caption(citation(u))
                ids = escape(' '.join(u['id'] for u in group))
                st.markdown(f'<div class="reading" data-qa-units="{ids}" lang="{group[0]["language"]}">{diff_html(changes,side)}</div>',unsafe_allow_html=True)
        st.download_button('导出差异明细',json.dumps(changes,ensure_ascii=False,indent=2),file_name=f'{cid}.json',mime='application/json')

elif mode=='术语分布':
    render_statistics(data,reviews or {},show_unit)

elif mode=='原典问答':
    render_qa(data)

elif is_developer and mode=='覆盖清单':
    dev_ui.render_coverage(data,reviews)

elif is_developer and mode=='审核与资料':
    dev_ui.render_review(data,reviews,show_unit,verified)

with st.sidebar.container(key='edition_colophon').expander('语料与版本'):
    st.write('《1844 年经济学哲学手稿》与穆勒笔记')
    st.caption(f'MEGA² 历史考证版 · {len(data["sections"])} 个专题 · {data.get("release", __version__)}')

render_selection_tool(data)
