"""Pipeline checks with deterministic model replies and the project's real retriever."""
import pytest

from paris.qa import ask, SIDE_CHAR_LIMIT


def corpus():
    units = []
    groups = []
    paragraphs = [
        ('A', '本段说明使用条件。'),
        ('B', '生产者面对自己的产品。'),
        ('C', '一个无关段落。'),
    ]
    for i, (aid, text) in enumerate(paragraphs):
        units.extend([
            dict(id=f'de_{aid}', language='de', sequence=i, text=f'Dokument {aid}'),
            dict(id=f'zh_{aid}', language='zh', sequence=i, text=text),
        ])
        groups.append(dict(id=aid, section_id='one', de_ids=[f'de_{aid}'], zh_ids=[f'zh_{aid}']))
    return dict(units=units, alignments=groups)


def replies(*responses):
    calls = []

    def complete(system, payload):
        calls.append(payload)
        return responses[len(calls) - 1]

    return complete, calls


def response(uid='zh_B', quote='面对自己的产品'):
    return {'claims': [{'text': '这段说明生产者和产品之间的关系。', 'evidence': [
        dict(unit_id=uid, quote=quote, printed_page='999', alignment_id='invented')
    ]}]}


def test_answer_is_bound_to_local_bilingual_group():
    api, calls = replies({'terms': ['产品', 'Produzent']}, response())
    result = ask(corpus(), '人和自己的造物有什么关系？', api)
    assert result['candidates'] == ['B']
    assert result['claims'][0]['evidence'] == [
        dict(unit_id='zh_B', quote='面对自己的产品', alignment_id='B')]
    assert [s['unit_id'] for s in calls[1]['sources']] == ['de_B', 'zh_B']
    assert calls[0] == {'question': result['question']}
    assert 'terms' not in calls[1]


@pytest.mark.parametrize('uid,quote', [
    ('zh_C', '一个无关段落。'), ('de_B', '面对自己的产品'), ('zh_B', '改写后的句子'),
    ('zh_B', ' '), ([], '产品'),
])
def test_invalid_quote_or_unit_rejected(uid, quote):
    api, _ = replies({'terms': ['产品']}, response(uid, quote))
    with pytest.raises(ValueError, match='逐字核实'):
        ask(corpus(), '问题', api)


def test_no_hits_skips_second_request_and_insufficient_model_result_is_distinct():
    api, calls = replies({'terms': ['税收制度']})
    result = ask(corpus(), '没有命中的问题', api)
    assert result['claims'] == result['candidates'] == []
    assert len(calls) == 1
    api, _ = replies({'terms': ['产品']}, {'claims': []})
    result = ask(corpus(), '有命中但不能回答的问题', api)
    assert result['claims'] == [] and result['candidates'] == ['B']
    api, _ = replies({'terms': ['产品']}, {})
    with pytest.raises(ValueError, match='回答格式'):
        ask(corpus(), '格式错误', api)


def test_request_and_source_budget():
    api, calls = replies()
    with pytest.raises(ValueError, match='500'):
        ask(corpus(), '问' * 501, api)
    assert calls == []
    data = corpus()
    unit = next(u for u in data['units'] if u['id'] == 'zh_B')
    unit['text'] = '开头。' + '前文。' * 1200 + unit['text']
    api, calls = replies({'terms': ['产品']}, response())
    assert ask(data, '问题', api)['claims']
    fragment = next(s['text'] for s in calls[1]['sources'] if s['unit_id'] == 'zh_B')
    assert len(fragment) <= SIDE_CHAR_LIMIT
    assert '面对自己的产品' in fragment and '开头。' not in fragment
    api, _ = replies({'terms': ['产品']}, response(quote='开头。'))
    with pytest.raises(ValueError, match='逐字核实'):
        ask(data, '问题', api)


def test_followup_can_use_preceding_group_even_if_terms_miss():
    api, _ = replies({'terms': ['产品']}, response())
    previous = ask(corpus(), '人和自己的造物有什么关系？', api)
    api, calls = replies({'relation': 'followup', 'terms': ['假定'], 'neighbor': 'before'},
                         response('zh_A', '使用条件'))
    second = ask(corpus(), '前一段所说的条件呢？', api, previous=previous)
    assert second['candidates'] == ['A', 'B']
    assert second['claims'][0]['evidence'][0]['alignment_id'] == 'A'
    assert calls[0]['previous']['question'] == previous['question']
    assert len(calls) == 2
    assert calls[1]['previous'] == calls[0]['previous']
    assert 'previous' not in second


def test_new_topic_drops_prior_summary_anchors_and_neighbors():
    api, _ = replies({'terms': ['产品']}, response())
    previous = ask(corpus(), '生产者与产品有什么关系？', api)
    api, calls = replies({'relation': 'new', 'terms': ['无关段落'], 'neighbor': 'before'},
                         response('zh_C', '一个无关段落。'))
    result = ask(corpus(), '换个问题', api, previous=previous)
    assert len(calls) == 2
    assert 'previous' in calls[0] and 'previous' not in calls[1]
    assert result['candidates'] == ['C']
    assert {s['alignment_id'] for s in calls[1]['sources']} == {'C'}


def test_invalid_relation_does_not_trigger_another_call():
    api, calls = replies({'terms': ['产品'], 'relation': 'maybe'})
    with pytest.raises(ValueError, match='承接上文'):
        ask(corpus(), '为什么？', api, previous=dict(question='原问题', claims=[]))
    assert len(calls) == 1


def test_selected_edition_and_passage_survive_empty_search():
    data = corpus()
    quote = '另一版本的原话'
    data['units'].append(dict(id='zh_other', language='zh', sequence=0, text='前文' * 1000 + quote))
    data['comparisons'] = [dict(id='edition_pair', left_ids=['zh_B'], right_ids=['zh_other'])]
    selection = dict(units='zh_other', text=quote)
    api, calls = replies({'terms': []}, response('zh_other', quote))
    result = ask(data, '这句话是什么意思？', api, selection=selection)
    assert len(calls) == 2
    assert calls[0]['selection'] == calls[1]['selection'] == result['selection']
    source = calls[1]['sources'][0]
    assert source['unit_id'] == 'zh_other' and quote in source['text']
    assert len(source['text']) <= SIDE_CHAR_LIMIT
    assert result['claims'][0]['evidence'] == [dict(unit_id='zh_other', alignment_id='B', quote=quote)]
    api, calls = replies({'relation': 'followup', 'terms': []}, response('zh_other', quote))
    ask(data, '那这个词呢？', api, previous=result)
    assert calls[0]['previous']['selection'] == calls[1]['selection'] == result['selection']
    assert calls[1]['sources'][0]['unit_id'] == 'zh_other'
    api, calls = replies({'relation': 'new', 'terms': ['无关段落']}, response('zh_C', '无关段落'))
    new = ask(data, '另一个问题', api, previous=result)
    assert 'selection' not in new and 'selection' not in calls[1] and 'previous' not in calls[1]


@pytest.mark.parametrize('selection', [
    dict(units='zh_B', text='选错段落'), dict(units='de_A de_B', text='Dokument'),
    dict(units='missing', text='原话'), dict(units='zh_B', text='长' * 501),
])
def test_unverifiable_selection_does_not_make_an_api_call(selection):
    api, calls = replies()
    with pytest.raises(ValueError, match='选'):
        ask(corpus(), '解释', api, selection=selection)
    assert not calls
