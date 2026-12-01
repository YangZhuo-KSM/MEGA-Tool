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
    assert app.title[0].value == '原典问答'
    submit(app, QUESTION)
    assert ask.call_count == 1
    assert any(QUOTE in block.value for block in app.markdown)
    assert any('第267—268页' in caption.value for caption in app.caption)
    assert any('整段范围' in caption.value for caption in app.caption)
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


def test_missing_key_leaves_literal_locator_available(research, monkeypatch):
    app, ask = research
    monkeypatch.delenv('DEEPSEEK_API_KEY')
    del app.session_state['qa_connection']
    app.run()
    assert app.button(key='qa_connect')
    assert any('连接模型' in item.value for item in app.caption)
    assert not any(button.key == 'qa_submit' for button in app.button)
    app.sidebar.radio(key='workspace').set_value('页码索引').run()
    assert not any('原典问答' in item.label for item in app.expander)
    app.text_area(key='locator_query').set_value(QUOTE).run()
    assert app.button(key='locate_alienation_zh_006_alienation_006')
    ask.assert_not_called()
