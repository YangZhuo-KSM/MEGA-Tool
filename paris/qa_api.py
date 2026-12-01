"""Chat Completions client shared by the connection test and research Q&A."""
import json
import os
from dataclasses import dataclass, field
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


DEEPSEEK_URL = 'https://api.deepseek.com/chat/completions'
DEFAULT_MODEL = 'deepseek-flash'


def chat_url(address):
    address = address.strip().rstrip('/')
    try:
        url = urlsplit(address)
        host = url.hostname
        _ = url.port
    except ValueError:
        raise ValueError('请输入有效的 API 地址。') from None
    if (not host or url.username is not None or url.password is not None or '?' in address
            or '#' in address or '\\' in address or any(c.isspace() or ord(c) < 32 for c in address)):
        raise ValueError('请输入有效的 API 地址，地址中不能包含账号、密码或查询参数。')
    if url.scheme != 'https' and not (url.scheme == 'http' and host in ('localhost', '127.0.0.1', '::1')):
        raise ValueError('云端 API 请使用 HTTPS；本机服务也可使用 HTTP。')
    return address if url.path.endswith('/chat/completions') else address + '/chat/completions'


def _api_key(value):
    key = value.strip()
    if not key or not key.isascii() or any(not 33 <= ord(c) <= 126 for c in key):
        raise ValueError('请输入有效的 API Key。')
    return key


@dataclass(frozen=True)
class Connection:
    endpoint: str
    model: str
    key: str = field(repr=False)

    @classmethod
    def from_fields(cls, address, model, key):
        endpoint = chat_url(address)
        if not model.strip():
            raise ValueError('请输入模型名。')
        return cls(endpoint, model.strip(), _api_key(key))


def environment_connection():
    key = os.environ.get('DEEPSEEK_API_KEY', '').strip()
    if key:
        return Connection.from_fields(DEEPSEEK_URL, os.environ.get('MEGA_QA_MODEL', '').strip() or DEFAULT_MODEL, key)
    return None


def configured():
    return environment_connection() is not None


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


urlopen = build_opener(_NoRedirect()).open


def _request_json(request, key, timeout):
    request.add_unredirected_header('Authorization', 'Bearer ' + key)
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except HTTPError as exc:
        hint = {400: '请核对模型名及 JSON 输出支持。', 401: '请检查 API 密钥。',
                402: '请检查 API 账户余额。', 403: '请检查 API 访问权限。',
                404: '请检查 API 地址和模型名。',
                429: '请求频率受限，请稍后再试。'}.get(exc.code, '请稍后再试。')
        raise OSError(f'模型请求失败（HTTP {exc.code}）。{hint}') from None
    except (URLError, OSError, HTTPException):
        raise OSError('未能连接模型服务或请求超时。请检查地址和网络。') from None
    except (ValueError, UnicodeError):
        raise ValueError('模型服务返回的数据无法解析。请检查 API 地址。') from None


def list_models(endpoint, key):
    url = chat_url(endpoint).removesuffix('/chat/completions') + '/models'
    data = _request_json(Request(url, headers={'Accept': 'application/json'}), _api_key(key), timeout=10)
    rows = data.get('data') if isinstance(data, dict) else None
    if not isinstance(rows, list):
        raise ValueError('服务商未提供兼容的模型列表。')
    names = [row['id'] for row in rows if isinstance(row, dict) and isinstance(row.get('id'), str)
             and row['id'].strip() and (not isinstance(row.get('output_modalities'), list)
                                       or 'text' in row['output_modalities'])]
    return list(dict.fromkeys(names))


def complete(system, payload, *, connection=None):
    connection = connection or environment_connection()
    if connection is None:
        raise ValueError('请先连接模型，或设置 DEEPSEEK_API_KEY。')
    body = {
        'model': connection.model,
        'messages': [
            {'role': 'system', 'content': system},
            {'role': 'user', 'content': json.dumps(payload, ensure_ascii=False)},
        ],
        'response_format': {'type': 'json_object'},
    }
    if connection.endpoint == DEEPSEEK_URL:
        body.update(thinking={'type': 'disabled'}, max_tokens=2400, temperature=0)
    request = Request(connection.endpoint,
                      data=json.dumps(body, ensure_ascii=False).encode('utf-8'),
                      headers={'Content-Type': 'application/json'}, method='POST')
    envelope = _request_json(request, connection.key, timeout=45)
    try:
        choice = envelope['choices'][0]
        if choice['finish_reason'] != 'stop':
            raise ValueError
        result = json.loads(choice['message']['content'])
        if not isinstance(result, dict):
            raise ValueError
    except (IndexError, KeyError, TypeError, ValueError):
        raise ValueError('模型未返回完整的 JSON 数据。请确认模型支持 JSON 输出。') from None
    return result


def probe(connection):
    result = complete('只返回 JSON 对象 {"ok":true}。', {'request': 'connection test'}, connection=connection)
    if result.get('ok') is not True:
        raise ValueError('已收到模型回复，但它未按要求返回 JSON 测试结果。')
