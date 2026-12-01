"""Scoped, reproducible term research."""
import altair as alt
import csv
import hashlib
import io
import json
import streamlit as st
from .stats import research_distribution
from .reader_ui import request_jump
from .reading import reading_targets
from .corpus import index


@st.cache_data(max_entries=32)
def _cached_distribution(_data,_reviews,release,reviews_fp,queries,language,edition_ids,section_ids,
                         primary_only,confirmed_only,case_sensitive,whole_word):
    return research_distribution(_data,_reviews,list(queries),language,list(edition_ids),list(section_ids),
                                 primary_only,confirmed_only,case_sensitive,whole_word)


def render_statistics(data,reviews,show_unit):
    language=st.selectbox('语言',['de','zh'],format_func=lambda k:'德文' if k=='de' else '中文',key='stats_language')
    editions=index(data['editions']); sections=index(data['sections']); units=index(data['units'])
    choices=[e['id'] for e in data['editions'] if e['language']==language]
    with st.form('stats_form',border=False):
        queries=st.text_area('词语或短语（每行一项）',value='Arbeit' if language=='de' else '劳动',key='stats_queries_'+language)
        with st.expander('统计范围与匹配方式'):
            selected_editions=st.multiselect('版本',choices,default=choices,key='stats_editions_'+language,format_func=lambda k:editions[k]['short_title'])
            selected_sections=st.multiselect('专题',list(sections),default=list(sections),key='stats_sections',format_func=lambda k:sections[k]['title'])
            primary=st.checkbox('仅主读版本',True,key='stats_primary')
            confirmed=st.checkbox('仅人工确认对应的文本',False,key='stats_confirmed')
            case=st.checkbox('区分大小写',False,key='stats_case')
            word=st.checkbox('仅完整德文词',False,key='stats_word',disabled=language=='zh')
        st.form_submit_button('统计',type='primary')
    reviews_fp=hashlib.sha256(json.dumps(reviews,sort_keys=True,ensure_ascii=False).encode()).hexdigest() if reviews else ''
    report=_cached_distribution(data,reviews,data.get('release'),reviews_fp,tuple(queries.splitlines()),language,
        tuple(selected_editions),tuple(selected_sections),primary,confirmed,case,word and language=='de')
    scope_labels = ['仅主读版本'] if primary else ['比较版本分别计数']
    if len(selected_editions)!=len(choices):
        scope_labels.append(f'已选 {len(selected_editions)}/{len(choices)} 个版本')
    scope_labels.append(f'{len(selected_sections)} 个专题')
    if confirmed:
        scope_labels.append('仅人工确认')
    if case:
        scope_labels.append('区分大小写')
    if word and language=='de':
        scope_labels.append('完整词')
    num_queries=len(report['scope']['queries'])
    counting_note='按字面匹配计数，每个收录文本单元只计入一次。'
    if num_queries>1:
        counting_note+='各查询的命中可能重叠。'
    if not primary:
        counting_note+='导出结果按 edition_id 区分版本。'
    st.caption(f'{" · ".join(scope_labels)} · {report["scope"]["units"]} 个文本单元，{num_queries} 项独立查询。',help=counting_note)
    summary_rows=[{'查询':r['query'],'专题':r['section'],'出现次数':r['count'],'范围内文本单元':r['units']} for r in report['summary']]
    if any(r['出现次数']>0 for r in summary_rows):
        num_topics=len({r['专题'] for r in summary_rows})
        topic_axis=alt.Axis(title=None,labelFontSize=14,labelPadding=8,
                            labelLimit=alt.ExprRef(expr='containerSize()[0] < 520 ? 112 : 260'))
        query_legend=None
        if num_queries>1:
            query_legend=alt.Legend(orient='top',title=None,labelFontSize=14,labelLimit=136,
                                    columns=alt.ExprRef(expr='max(1, floor(containerSize()[0] / 168))'))
        chart=alt.Chart(alt.Data(values=summary_rows)).mark_bar().encode(
            y=alt.Y('专题:N',sort='-x',axis=topic_axis),
            x=alt.X('出现次数:Q',axis=alt.Axis(labelFontSize=14,titleFontSize=14,tickCount=4)),
            color=alt.Color('查询:N',legend=query_legend),
            yOffset='查询:N',
            tooltip=['专题:N','查询:N','出现次数:Q'])
        st.altair_chart(chart,width='stretch',height=60+28*num_topics*max(1,num_queries))
    st.dataframe(summary_rows,hide_index=True)
    if not report['hits']: st.info('当前范围无命中。可调整查询或筛选；空结果也可导出。')
    output=io.StringIO(newline='')
    columns=['query','unit_id','section_id','edition_id','count','citation','source','citation_notes','text','spans','alignment_ids','review_states','proofread_status']
    writer=csv.DictWriter(output,fieldnames=columns); writer.writeheader()
    for row in report['hits']:
        writer.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,list) else v for k,v in row.items()})
    sig=(queries,language,tuple(selected_editions),tuple(selected_sections),primary,confirmed,case,word and language=='de')
    if st.session_state.get('stats_sig')!=sig:
        st.session_state['stats_sig']=sig
        st.session_state['stats_page']=1
    page_size=20
    num_pages=max(1,(len(report['hits'])+page_size-1)//page_size)
    current=st.pagination(num_pages,key='stats_page') if num_pages>1 else 1
    for row in report['hits'][(current-1)*page_size:current*page_size]:
        u=units[row['unit_id']]
        with st.expander(f'{row["query"]} · {u["label"]} · {row["count"]}次 · {editions[u["edition_id"]]["short_title"]}'):
            show_unit(u,row['query'],case,word and language=='de',prefix=f'stats_{report["scope"]["queries"].index(row["query"])}')
            for target in reading_targets(data,u['id']):
                if st.button('到对读位置',key=f'stats_jump_{report["scope"]["queries"].index(row["query"])}_{u["id"]}_{target["alignment_id"]}'):
                    request_jump(target['alignment_id'],u['id'],row['query'],target['via_comparison'],case,word and language=='de')
    st.download_button('导出逐条命中 CSV',('\ufeff'+output.getvalue()).encode('utf-8'),file_name='term_hits.csv',mime='text/csv')
    st.download_button('导出查询条件、分布与原文 JSON',json.dumps(report,ensure_ascii=False,indent=2),file_name='term_research.json',mime='application/json')
