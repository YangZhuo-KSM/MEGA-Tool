import io
import json
from urllib.error import HTTPError

import pytest

from paris import qa_api


def test_unconfigured_client_makes_no_request(monkeypatch):
    monkeypatch.delenv('DEEPSEEK_API_KEY', raising=False)
    monkeypatch.setattr(qa_api, 'urlopen', lambda *a, **kw: pytest.fail('unexpected request'))
    assert not qa_api.configured()
    with pytest.raises(ValueError, match='DEEPSEEK_API_KEY'):
        qa_api.complete('system', {})


def test_http_error_hides_sensitive_response(monkeypatch):
    monkeypatch.setenv('DEEPSEEK_API_KEY', 'test-only')

    def reject(request, timeout):
        raise HTTPError(request.full_url, 401, 'private server message', {}, None)

    monkeypatch.setattr(qa_api, 'urlopen', reject)
    with pytest.raises(OSError, match='401') as exc:
        qa_api.complete('system', {})
    assert 'test-only' not in str(exc.value)
    assert 'private' not in str(exc.value)


@pytest.mark.parametrize('content, reason', [(' ', 'stop'), ('{}', 'length'), ('[]', 'stop')])
def test_incomplete_answer_is_reported(monkeypatch, content, reason):
    monkeypatch.setenv('DEEPSEEK_API_KEY', 'test-only')
    envelope = {'choices': [{'message': {'content': content}, 'finish_reason': reason}]}
    monkeypatch.setattr(qa_api, 'urlopen', lambda *a, **kw: io.BytesIO(json.dumps(envelope).encode()))
    with pytest.raises(ValueError, match='完整'):
        qa_api.complete('system', {})


def test_custom_probe_uses_the_selected_address_key_and_model(monkeypatch):
    monkeypatch.setenv('DEEPSEEK_API_KEY', 'environment-only')
    connection = qa_api.Connection.from_fields('https://example.org/api/v1/', 'other-model', 'session-only')
    requests = []

    def reply(request, timeout):
        requests.append(request)
        return io.BytesIO(b'{"choices":[{"message":{"content":"{\\"ok\\":true}"},"finish_reason":"stop"}]}')

    monkeypatch.setattr(qa_api, 'urlopen', reply)
    qa_api.probe(connection)
    request, = requests
    assert request.full_url == 'https://example.org/api/v1/chat/completions'
    assert request.get_header('Authorization') == 'Bearer session-only'
    body = json.loads(request.data)
    assert body['model'] == 'other-model' and 'thinking' not in body
    assert body['response_format'] == {'type': 'json_object'}
    assert 'session-only' not in repr(connection)
    assert qa_api.chat_url(request.full_url) == request.full_url


@pytest.mark.parametrize('address', ['http://example.org/v1', 'https://user:pass@example.org',
                                     'https://example.org/v1?token=private', 'file:///tmp/model', ''])
def test_invalid_endpoint_is_rejected(address):
    with pytest.raises(ValueError):
        qa_api.Connection.from_fields(address, 'model', 'key')


def test_probe_rejects_json_with_the_wrong_shape(monkeypatch):
    connection = qa_api.Connection.from_fields('http://127.0.0.1:9300/v1', 'model', 'test-key')
    monkeypatch.setattr(qa_api, 'complete', lambda *a, **k: {'ok': 'true'})
    with pytest.raises(ValueError, match='JSON'):
        qa_api.probe(connection)
