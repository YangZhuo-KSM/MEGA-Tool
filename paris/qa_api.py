"""Optional DeepSeek JSON client for research questions."""
import json
import os
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def configured():
    return bool(os.environ.get('DEEPSEEK_API_KEY', '').strip())


def complete(system, payload):
    key = os.environ.get('DEEPSEEK_API_KEY', '').strip()
    if not key:
        raise ValueError('请设置 DEEPSEEK_API_KEY 并重新启动程序。')
    body = {
        'model': os.environ.get('MEGA_QA_MODEL', '').strip() or 'deepseek-flash',
        'messages': [
            {'role': 'system', 'content': system},
            {'role': 'user', 'content': json.dumps(payload, ensure_ascii=False)},
        ],
        'thinking': {'type': 'disabled'},
        'response_format': {'type': 'json_object'},
        'max_tokens': 2400,
        'temperature': 0,
    }
    request = Request('https://api.deepseek.com/chat/completions',
                      data=json.dumps(body, ensure_ascii=False).encode('utf-8'),
                      headers={'Content-Type': 'application/json'}, method='POST')
    request.add_unredirected_header('Authorization', 'Bearer ' + key)
    try:
        with urlopen(request, timeout=45) as response:
            envelope = json.load(response)
    except HTTPError as exc:
        hint = {400: '请检查 MEGA_QA_MODEL 配置。', 401: '请检查 API 密钥。',
                402: '请检查 API 账户余额。', 403: '请检查 API 访问权限。',
                429: '请求频率受限，请稍后再试。'}.get(exc.code, '请稍后再试。')
        raise OSError(f'DeepSeek 请求失败（HTTP {exc.code}）。{hint}') from None
    except (URLError, OSError, HTTPException):
        raise OSError('未能连接 DeepSeek 或请求超时。请检查网络后重试。') from None
    except (ValueError, UnicodeError):
        raise ValueError('DeepSeek 返回的数据无法解析，请重试。') from None
    try:
        choice = envelope['choices'][0]
        if choice['finish_reason'] != 'stop':
            raise ValueError
        result = json.loads(choice['message']['content'])
        if not isinstance(result, dict):
            raise ValueError
    except (IndexError, KeyError, TypeError, ValueError):
        raise ValueError('DeepSeek 未返回完整的问答数据，请重试。') from None
    return result
