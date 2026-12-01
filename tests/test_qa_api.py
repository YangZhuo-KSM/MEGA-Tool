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
