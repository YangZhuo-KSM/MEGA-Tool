"""Developer-only coverage, review, and diagnostic UI."""
import json

import streamlit as st

from .corpus import aligned_units, index
from .coverage import load_plan, coverage_rows, WORKS
from .reader_ui import request_jump
from .reviews import review_state, save_review
from .sampling import load_plan as load_sampling_plan


WORKSPACE_ICONS = {
    '覆盖清单': ':material/checklist:',
    '审核与资料': ':material/fact_check:',
}
STATE_LABELS={'uncertain':'对应待你确认','automatically_aligned':'自动对齐 · 待核验','manually_verified':'对应已人工确认','stale':'文本已变更 · 需要重新确认'}


def render_sidebar_metrics(data, reviews):
    verified=sum(review_state(data,a,reviews)[0]=='manually_verified' for a in data['alignments'])
    metrics_row=st.sidebar.container(horizontal=True)
    metrics_row.metric('对照组',len(data['alignments']))
    metrics_row.metric('已确认',verified)
    metrics_row.metric('专题',len(data['sections']))
    return verified


def render_reader_badge(head, data, group, reviews):
    state,record=review_state(data,group,reviews)
    state_text={'manually_verified':'对应已人工确认','uncertain':'对应待确认','stale':'原确认已过期','automatically_aligned':'自动对齐 · 待确认'}[state]
    state_color={'manually_verified':'green','uncertain':'orange','stale':'red','automatically_aligned':'gray'}[state]
    state_icon={'manually_verified':':material/verified:','stale':':material/history:'}.get(state)
    head.badge(state_text,color=state_color,icon=state_icon)
    return state, record


def reader_review_details(state, record):
    if record and record.get('note'):
        st.caption('核验备注：'+record['note'])
    return dict(review=record,effective_review_state=state)


def coverage_table(data,reviews):
    rows=coverage_rows(data,reviews,load_plan(data))
    def ratio(n,d): return f'{n}/{d}（{n/d:.0%}）' if d else '尚无收录'
    return [dict(手稿=WORKS[r['work']],题目=r['title'],状态=r['state'],已收录对应组=r['groups'],
        全文收录比例='分母未建立' if r['collected_ratio'] is None else f'{r["collected_ratio"]:.0%}',
        已收录文本AI扫描校订=ratio(r['scan_checked'],r['units']),人工对应确认=ratio(r['confirmed'],r['groups']),
        德文目录起始页=r['de_start'] or '待定位',中文目录起始页=r['zh_start'] or '待定位') for r in rows]


def render_coverage(data,reviews):
    plan=load_plan(data); rows=coverage_rows(data,reviews,plan)
    metrics=st.container(horizontal=True,gap='large')
    metrics.metric('已有片段的目录项',f'{sum(r["groups"]>0 for r in rows)}/{len(rows)}',width='content')
    checked=sum(r['scan_checked'] for r in rows); unit_count=sum(r['units'] for r in rows)
    metrics.metric('AI 扫描校订（文本）',f'{checked}/{unit_count}',width='content')
    confirmed=sum(r['confirmed'] for r in rows); groups=sum(r['groups'] for r in rows)
    metrics.metric('人工确认（对应组）',f'{confirmed}/{groups}',width='content')
    st.caption('校订与确认的分母为已收录文本和对应组。全文单元总数已核定的目录项才计算全文收录比例。')
    st.dataframe(coverage_table(data,reviews),hide_index=True)
    with st.expander('目录与页码依据'):
        st.write(plan['basis'])
        st.write('起始页据目录图像录入。逐页映射可在页码索引查阅。')
    st.markdown('### 阅读已收录片段')
    readers=st.container(horizontal=True)
    for row in rows:
        if row['groups']:
            a=next(a for a in data['alignments'] if a['section_id'] in row['section_ids'])
            if readers.button(row['title'],key='coverage_'+row['id'],type='tertiary'):
                request_jump(a['id'])
    st.download_button('导出覆盖清单与计算依据',json.dumps(dict(plan=plan,coverage=rows,
        denominator_note='checked_ratio分母为已收录文本单元；confirmed_ratio分母为已收录对应组；全文分母未知时collected_ratio=null。'),ensure_ascii=False,indent=2),
        file_name='research-coverage.json',mime='application/json')


def review_badge(data,alignment,reviews):
    state,record=review_state(data,alignment,reviews)
    text=STATE_LABELS[state]
    if state=='manually_verified':
        st.badge(f'{text} · {record["reviewer"] if record else alignment["verified_by"]}',color='green',icon=':material/verified:')
    else:
        st.badge(text,color={'uncertain':'orange','automatically_aligned':'gray','stale':'red'}[state],
                 icon=':material/history:' if state=='stale' else None)
    if record and record.get('note'):
        st.caption('核验备注：'+record['note'])


def render_review(data, reviews, show_unit, verified):
    alignments=index(data['alignments'])
    sources=index(data['sources'])
    st.caption('转录文字由 AI 对照扫描页整理。人工核验记录绑定文本和页码，变更后需重新确认。')
    suggested = {}
    try:
        sampling = load_sampling_plan(data)
    except (ValueError, OSError, KeyError) as exc:
        st.warning(str(exc)); sampling = None
    if sampling:
        suggested = {r['alignment_id']:r['reasons'] for r in sampling['recommended']}
        done = sum(review_state(data,alignments[k],reviews)[0]=='manually_verified' for k in suggested)
        st.write(f'本轮建议核查 {len(suggested)}/{len(sampling["scope_ids"])} 组，已确认 {done}/{len(suggested)}。')
        with st.expander('人工抽样标准与清单'):
            st.write('抽样核验只确认已检查的对应组。')
            st.markdown('普通文本按专题、来源版本及长短段分层，暂取20%且每层至少2组；另补跨页、照录疑点、多单元对应的代表组，未解决疑点单列。比例是试运行规则，不是统计质量保证。')
            st.markdown('每个抽中组检查两侧原页：无漏字/漏句/重复/错序，否定词和术语忠实，对应起止完整，版本与页码准确。发现影响研究的错误，先保留待审，扩大同页及同类检查；用于论文引用的片段另行逐条核对。')
            st.dataframe([{'组ID':k,'选中理由':'；'.join(v)} for k,v in suggested.items()],hide_index=True)
            st.download_button('下载本轮抽样清单',json.dumps(sampling,ensure_ascii=False,indent=2),file_name='sampling-plan.json',mime='application/json')
    sampled_only=st.toggle('只看建议核查组',key='sampled_only',disabled=not bool(suggested))
    batch=st.selectbox('审核批次',sorted({a['review_batch'] for a in data['alignments']}),format_func=lambda x:f'第{x}批 · {sum(a["review_batch"]==x for a in data["alignments"])}组')
    for a in [a for a in data['alignments'] if a['review_batch']==batch and (not sampled_only or a['id'] in suggested)]:
        with st.expander(f'{a["id"]} · {a["label"]}'):
            if a['id'] in suggested: st.caption('核查理由：'+'；'.join(suggested[a['id']]))
            review_badge(data,a,reviews)
            de,zh=aligned_units(data,a)
            for col,group in zip(st.columns(2,gap='large'),[de,zh]):
                with col:
                    for u in group:
                        show_unit(u,prefix='review')
            with st.form(f'review_form_{a["id"]}'):
                top=st.columns(2)
                reviewer=top[0].text_input('核验人',key=f'name_{a["id"]}')
                decision=top[1].selectbox('结论',['确认对应','保留待审'],key=f'decision_{a["id"]}')
                note=st.text_area('核验说明',key=f'note_{a["id"]}')
                checked=st.checkbox('我已查看本组原文、译文与来源页码',key=f'checked_{a["id"]}')
                if st.form_submit_button('保存我的核验'):
                    if not checked:
                        st.error('请先核对本组文本和页码。')
                    else:
                        try:
                            save_review(data,a,reviewer,note,'manually_verified' if decision=='确认对应' else 'uncertain')
                            st.rerun()
                        except (ValueError,OSError) as exc:
                            st.error(str(exc))
    st.markdown('### 收录范围')
    st.dataframe(coverage_table(data,reviews),hide_index=True)
    primary_units=[u for u in data['units'] if u.get('role','primary')=='primary']
    checked_units=sum(u.get('proofread_status')=='scan_checked_ai' for u in primary_units)
    st.caption(f'当前主读样本：{len(primary_units)} 个文本单元，AI扫描校订 {checked_units}/{len(primary_units)}；人工对应确认 {verified}/{len(data["alignments"])}。全文总段落数尚未建立，不报告全文覆盖百分比。')
    st.markdown('### 版本与资料')
    for e in data['editions']:
        with st.expander(e['short_title']):
            st.json(e)
            st.write('来源文件：'+sources[e['source_id']]['file_name'])
    st.caption('标题标签为项目导航文字。纯文本转录不复现字重和斜体，中文注号保留；需要研究排版和手稿符号时请查看原页。')
