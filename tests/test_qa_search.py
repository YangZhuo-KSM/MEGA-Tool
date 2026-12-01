from paris.corpus import load_corpus
from paris.qa_search import retrieve


def test_query_terms_rank_whole_alignment_groups():
    data = load_corpus()
    terms = ['对象化', '对象的丧失', 'Vergegenständlichung']
    assert retrieve(data, terms, limit=2) == ['alienation_006', 'alienation_007']


def test_normalization_unit_boundaries_and_empty_queries():
    data = {
        'units': [
            {'id': 'd1', 'text': 'Äußerung über die Straße'},
            {'id': 'd2', 'text': 'des Lebens'},
            {'id': 'z1', 'text': '生命的表现'},
        ],
        'alignments': [{'id': 'g', 'de_ids': ['d1', 'd2'], 'zh_ids': ['z1']}],
    }
    assert retrieve(data, ['  A\u0308USSERUNG\t ÜBER  ', 'STRASSE', '生命']) == ['g']
    assert retrieve(data, ['Straße des']) == []
    assert retrieve(data, [' ', '']) == []
    assert retrieve(data, ['生命'], limit=0) == []
