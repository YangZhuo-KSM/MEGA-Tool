"""One opt-in model connection in the current user's native credential store."""
import json
import sys

from .qa_api import Connection

TARGET = 'Mega2/ResearchQA/model'


def _windows(action, value):
    from win32ctypes.pywin32 import pywintypes, win32cred

    try:
        if action == 'load':
            record = win32cred.CredRead(TARGET, win32cred.CRED_TYPE_GENERIC)
            return record['CredentialBlob'].decode('utf-16-le')
        if action == 'forget':
            win32cred.CredDelete(TARGET, win32cred.CRED_TYPE_GENERIC)
        else:
            win32cred.CredWrite(dict(TargetName=TARGET, Type=win32cred.CRED_TYPE_GENERIC,
                                     Persist=win32cred.CRED_PERSIST_LOCAL_MACHINE, CredentialBlob=value))
    except pywintypes.error as exc:
        if exc.winerror != 1168 or action == 'save':  # ERROR_NOT_FOUND
            raise OSError from None


def _access(action, value=None):
    try:
        if sys.platform == 'win32':
            return _windows(action, value)
        if sys.platform == 'darwin':
            from keyring.backends.macOS import Keyring as NativeKeyring
        else:
            from keyring.backends.SecretService import Keyring as NativeKeyring
        vault = NativeKeyring()
        if action == 'load':
            return vault.get_password(TARGET, 'connection')
        if action == 'save':
            vault.set_password(TARGET, 'connection', value)
        elif vault.get_password(TARGET, 'connection') is not None:
            vault.delete_password(TARGET, 'connection')
    except Exception:
        # Backends may include request fields in errors. Never expose their messages.
        raise OSError('无法访问本机凭据库。可取消「在本机记住」并仅在本次会话使用。') from None


def load():
    raw = _access('load')
    if raw is None:
        return None
    try:
        values = json.loads(raw)
        return Connection.from_fields(values['endpoint'], values['model'], values['key'])
    except (AttributeError, KeyError, TypeError, ValueError):
        raise ValueError('本机保存的模型配置无法读取。请重新连接或忘记此配置。') from None


def save(connection):
    _access('save', json.dumps(dict(endpoint=connection.endpoint, model=connection.model,
                                    key=connection.key), ensure_ascii=False))


def forget():
    _access('forget')
