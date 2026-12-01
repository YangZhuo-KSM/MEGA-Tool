from pathlib import Path
from unittest.mock import Mock

import pytest
from streamlit.testing.v1 import AppTest


APP = Path(__file__).resolve().parents[1] / 'app.py'
QUESTION = '对象化在什么条件下表现为对象的丧失？'
QUOTE = '在国民经济学假定的状况中'


@pytest.fixture(params=['0', '1'], ids=['public', 'developer'])
def research(monkeypatch, request, tmp_path):
    from paris import qa, qa_api

    def answer(data, question, complete, previous=None):
        return {
            'question': question,
            'terms': ['对象化'],
            'candidates': ['alienation_006'],
            'claims': [{'text': '本段指出了国民经济学的前提。',
                        'evidence': [{'unit_id': 'alienation_zh_006', 'quote': QUOTE}]}],
        }

    mock_ask = Mock(side_effect=answer)
    monkeypatch.setenv('MEGA_TOOL_DEVELOPER', request.param)
    monkeypatch.setattr('paris.edition.ROOT', tmp_path)
    monkeypatch.setattr(qa, 'ask', mock_ask)
    monkeypatch.setattr(qa_api, 'complete', Mock(side_effect=AssertionError('测试不应访问网络')))
    monkeypatch.setattr('paris.qa_settings._local_app', lambda: True)
    monkeypatch.setattr('paris.qa_vault.load', lambda: None)
    monkeypatch.setenv('DEEPSEEK_API_KEY', 'test-only')
    monkeypatch.setattr('paris.reviews.load_reviews', lambda: {})
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    app.sidebar.radio(key='workspace').set_value('原典问答').run()
    assert not app.exception
    return app, mock_ask


def submit(app, question):
    app.text_area(key='qa_draft').set_value(question)
    app.button(key='qa_submit').click().run()
    assert not app.exception


def test_evidence_opens_exact_reader_group_and_survives_navigation(research):
    app, ask = research
    assert [title.value for title in app.title] == ['跟MEGA-Tool AI聊聊疑惑？']
    submit(app, QUESTION)
    assert [title.value for title in app.title] == ['原典问答']
    assert ask.call_count == 1
    reference = next(block.value for block in app.markdown if 'href="#qa-note-1"' in block.value)
    assert QUOTE in reference and '①' in reference and '<sup' in reference
    assert '第267—268页' not in reference
    footnote = next(block.value for block in app.markdown if 'id="qa-note-1"' in block.value)
    assert '第267—268页' in footnote and '整段范围' in footnote
    parallel = next(item for item in app.expander if item.label == '展开原文对读')
    assert any('data-qa-units="alienation_de_006"' in p.value for p in parallel.markdown)
    assert any(f'<mark>{QUOTE}</mark>' in p.value for p in parallel.markdown)
    app.button(key='qa_read_0_0_alienation_006').click().run()
    assert app.sidebar.radio(key='workspace').value == '德中对读'
    assert app.session_state['reading_focus']['unit_id'] == 'alienation_zh_006'
    assert any(f'<mark>{QUOTE}</mark>' in block.value for block in app.markdown)
    app.sidebar.radio(key='workspace').set_value('原典问答').run()
    assert any(QUOTE in block.value for block in app.markdown)
    assert ask.call_count == 1


def test_followup_failure_keeps_prior_answer_and_new_question_can_abstain(research):
    app, ask = research
    submit(app, QUESTION)
    previous = app.session_state['qa_last_result']
    ask.side_effect = RuntimeError('服务暂时不可用')
    assert not any(item.key == 'qa_mode' for item in app.radio)
    submit(app, '为什么？')
    assert ask.call_args.kwargs['previous'] == previous
    assert any('服务暂时不可用' in item.value for item in app.error)
    assert app.text_area(key='qa_draft').value == '为什么？'
    assert app.session_state['qa_last_result'] == previous
    assert any(QUESTION in item.value for item in app.markdown)

    ask.side_effect = None
    ask.return_value = {'question': '未收录的问题', 'terms': [], 'candidates': [], 'claims': []}
    submit(app, '未收录的问题')
    assert ask.call_args.kwargs['previous'] == previous
    assert any('未找到足以回答' in item.value for item in app.info)
    assert not any(QUOTE in block.value for block in app.markdown)
    assert not any('href="#qa-note-' in block.value for block in app.markdown)


def test_missing_key_leaves_literal_locator_available(research, monkeypatch):
    app, ask = research
    monkeypatch.delenv('DEEPSEEK_API_KEY')
    del app.session_state['qa_connection']
    app.run()
    assert [title.value for title in app.title] == ['跟MEGA-Tool AI聊聊疑惑？']
    assert not any(button.key == 'qa_submit' for button in app.button)
    app.text_area(key='qa_draft').set_value(QUESTION)
    app.button(key='qa_connect').click().run()
    assert not app.exception
    assert app.selectbox(key='model_dialog_provider').value == 'DeepSeek'
    assert app.text_input(key='model_dialog_secret').value == ''
    assert app.text_area(key='qa_draft').value == QUESTION
    app.sidebar.radio(key='workspace').set_value('页码索引').run()
    assert not any('原典问答' in item.label for item in app.expander)
    app.text_area(key='locator_query').set_value(QUOTE).run()
    assert app.button(key='locate_alienation_zh_006_alienation_006')
    ask.assert_not_called()


def test_repeated_quotes_link_to_their_own_edition_in_workspace_and_dialog(monkeypatch):
    # A selection dialog can be open over an answer already citing the same passage.
    monkeypatch.setattr('paris.qa_ui.active_connection', lambda: object())
    app = AppTest.from_string("""
import streamlit as st
from paris.corpus import load_corpus
from paris.qa_ui import render_result, _show_selection_answer

data = load_corpus()
answer = st.session_state['answer']
render_result(data, answer)
_show_selection_answer(data, {'selection': {'text': '选择的引文'}, 'answer': answer})
""")
    collected = {'unit_id': 'alienation_zh_006', 'quote': QUOTE}
    single = {'unit_id': 'alienation_zh_single_006', 'quote': QUOTE}
    app.session_state['answer'] = {
        'question': QUESTION,
        'terms': [],
        'claims': [{'text': '比较 <两种> 中文版本。', 'evidence': [collected, single]},
                   {'text': '再次引用全集。', 'evidence': [collected]}],
    }
    app.run()
    assert not app.exception
    html = '\n'.join(block.value for block in app.markdown)
    assert '&lt;两种&gt;' in html and '<两种>' not in html
    for scope in ('qa', 'selection'):
        assert html.count(f'href="#{scope}-note-1"') == 2
        assert html.count(f'href="#{scope}-note-2"') == 1
        assert html.count(f'id="{scope}-note-1"') == html.count(f'id="{scope}-note-2"') == 1
        note = next(m.value for m in app.markdown if f'id="{scope}-note-2"' in m.value)
        assert '第52页' in note and '尚未独立核验' in note
