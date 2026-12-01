import sys
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from unittest.mock import Mock
from uuid import uuid4

import pytest
from streamlit.testing.v1 import AppTest
from paris import qa_api, qa_settings, qa_vault


FORM = """from paris.qa_settings import connection_fields
connection_fields('settings')"""


@pytest.fixture
def settings(monkeypatch):
    saved = []
    monkeypatch.setattr(qa_settings, '_local_app', lambda: True)
    monkeypatch.setattr(qa_vault, 'load', lambda: next(iter(saved), None))
    monkeypatch.setattr(qa_vault, 'save', lambda item: saved.__setitem__(slice(None), [item]))
    monkeypatch.setattr(qa_vault, 'forget', saved.clear)
    monkeypatch.setenv('DEEPSEEK_API_KEY', 'environment-only')
    monkeypatch.setattr(qa_api, 'list_models', lambda endpoint, key: ['custom-model', 'another-model'])
    return AppTest.from_string(FORM).run(), saved


def test_test_apply_remember_and_forget(settings, monkeypatch):
    app, saved = settings
    probe = Mock()
    monkeypatch.setattr(qa_api, 'probe', probe)
    app.selectbox[0].set_value(qa_settings.CUSTOM).run()
    app.text_input(key='settings_address').set_value('https://example.org/v1').run()
    assert app.button(key='settings_test').disabled and not probe.called
    app.text_input(key='settings_secret').set_value('session-key').run()
    app.button(key='settings_test').click().run()
    assert probe.call_count == 1 and app.success and not saved
    assert app.session_state['qa_connection'].key == 'environment-only'
    app.button(key='settings_apply').click().run()
    connection = app.session_state['qa_connection']
    assert connection.key == 'session-key' and not saved
    other = AppTest.from_string(FORM).run()
    assert other.session_state['qa_connection'].key == 'environment-only'
    app.checkbox[0].check().run()
    app.button(key='settings_apply').click().run()
    assert saved == [connection] and probe.call_count == 1
    restored = AppTest.from_string(FORM).run()
    assert restored.session_state['qa_connection'] == connection
    assert restored.text_input(key='settings_secret').value == ''
    restored.text_input(key='settings_address').set_value('https://another.example/v1').run()
    assert not restored.checkbox[0].value
    assert restored.button(key='settings_test').disabled and probe.call_count == 1
    restored.text_input(key='settings_secret').set_value('another-key').run()
    restored.button(key='settings_apply').click().run()
    assert saved == [connection]
    restored.run()
    restored.button(key='settings_forget').click().run()
    assert not saved and restored.session_state['qa_connection'].key == 'another-key'
    assert AppTest.from_string(FORM).run().session_state['qa_connection'].key == 'environment-only'


def test_shared_deployment_uses_session_keys_only(settings, monkeypatch):
    _, saved = settings
    monkeypatch.setattr(qa_settings, '_local_app', lambda: False)
    monkeypatch.setattr(qa_vault, 'load', lambda: pytest.fail('shared host vault accessed'))
    app = AppTest.from_string(FORM).run()
    assert app.session_state['qa_connection'] is None
    assert app.checkbox[0].disabled
    app.text_input(key='settings_secret').set_value('shared-session-key').run()
    app.button(key='settings_apply').click().run()
    assert app.session_state['qa_connection'].key == 'shared-session-key' and not saved


def test_provider_and_key_drive_catalog_and_manual_fallback(settings, monkeypatch):
    app, _ = settings
    catalog = Mock(return_value=['one', 'two'])
    monkeypatch.setattr(qa_api, 'list_models', catalog)
    app.selectbox(key='settings_provider').set_value('OpenAI').run()
    assert not any(field.label == 'API 地址' for field in app.text_input)
    assert not catalog.called and app.selectbox[1].disabled
    app.text_input(key='settings_secret').set_value('first-key').run()
    catalog.assert_called_once_with(qa_settings.PROVIDERS['OpenAI'], 'first-key')
    app.selectbox[1].set_value('two').run()
    assert catalog.call_count == 1
    catalog.side_effect = OSError('服务商没有模型列表')
    app.text_input(key='settings_secret').set_value('replacement').run()
    assert catalog.call_count == 2 and app.warning
    manual = next(field for field in app.text_input if field.label == '手动输入模型名')
    manual.set_value('my-deployment').run()
    app.button(key='settings_apply').click().run()
    assert app.session_state['qa_connection'].model == 'my-deployment'
    assert app.session_state['qa_connection'].key == 'replacement'
    app.run()
    app.selectbox(key='settings_provider').set_value('Google Gemini').run()
    assert not app.text_input(key='settings_secret').value and catalog.call_count == 2


@pytest.mark.skipif(sys.platform != 'win32', reason='Windows Credential Manager')
def test_windows_native_vault_round_trip(monkeypatch):
    monkeypatch.setattr(qa_vault, 'TARGET', 'Mega2/test/' + uuid4().hex)
    connection = qa_api.Connection.from_fields('https://example.org/v1', '测试模型', 'synthetic-key')
    try:
        assert qa_vault.load() is None
        qa_vault.save(connection)
        assert qa_vault.load() == connection
    finally:
        qa_vault.forget()
    assert qa_vault.load() is None


def test_custom_http_connection_drives_workspace_and_selection(monkeypatch):
    calls = []
    listings = []

    class Model(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            listings.append((self.path, self.headers['Authorization']))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"data":[{"id":"test-model"}]}')

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            payload = json.loads(body['messages'][1]['content'])
            calls.append((self.path, self.headers['Authorization'], body['model']))
            if 'sources' in payload:
                source = payload['sources'][0]
                answer = {'claims': [{'text': '测试解读', 'evidence': [
                    {'unit_id': source['unit_id'], 'quote': source['text'][:8]}]}]}
            elif 'question' in payload:
                answer = {'relation': 'new', 'terms': ['对象化']}
            else:
                answer = {'ok': True}
            content = json.dumps({'choices': [{'message': {'content': json.dumps(answer)},
                                               'finish_reason': 'stop'}]}).encode()
            self.send_response(200)
            self.send_header('Content-Length', str(len(content)))
            self.end_headers()
            self.wfile.write(content)

    monkeypatch.setenv('NO_PROXY', '127.0.0.1')
    monkeypatch.setattr(qa_settings, '_local_app', lambda: False)
    with ThreadingHTTPServer(('127.0.0.1', 0), Model) as service:
        thread = Thread(target=service.serve_forever, daemon=True)
        thread.start()
        try:
            # First-time setup from a selected passage keeps the original question.
            app = AppTest.from_string("""
import streamlit as st
from paris.corpus import load_corpus
from paris.qa_ui import render_qa, _show_selection_answer
data = load_corpus()
if st.session_state.get('qa_last_result'):
    render_qa(data)
else:
    _show_selection_answer(data, {'question':'解释这句话', 'selection': {
        'units':'alienation_zh_006', 'text':'在国民经济学假定的状况中'}})
""").run()
            app.selectbox[0].set_value(qa_settings.CUSTOM).run()
            app.text_input(key='selection_connection_address').set_value(
                f'http://127.0.0.1:{service.server_port}/v1').run()
            app.text_input(key='selection_connection_secret').set_value('test-key').run()
            assert listings == [('/v1/models', 'Bearer test-key')]
            assert any(item.options == ['test-model'] for item in app.selectbox)
            app.button(key='selection_connection_test').click().run()
            assert app.success and len(calls) == 1
            app.button(key='selection_connection_apply').click().run()
            assert not app.exception and not app.error
            assert app.session_state['qa_last_result']['selection']['unit_id'] == 'alienation_zh_006'
            app.run()
            app.text_area(key='qa_draft').set_value('对象化是什么意思？')
            app.button(key='qa_submit').click().run()
            assert not app.exception and not app.error
            assert app.session_state['qa_last_result']['claims'][0]['text'] == '测试解读'
            assert calls == [('/v1/chat/completions', 'Bearer test-key', 'test-model')] * 5
            assert len(listings) == 1
        finally:
            service.shutdown()
            thread.join()
