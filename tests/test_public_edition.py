from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from paris import edition


APP = Path(__file__).resolve().parents[1] / 'app.py'


@pytest.mark.parametrize('config, expected', [
    ('{"developer": true}', True),
    ('{"developer": false}', False),
    ('{"developer": "true"}', False),
    ('null', False),
    ('{', False),
])
def test_local_developer_config(monkeypatch, tmp_path, config, expected):
    monkeypatch.delenv('MEGA_TOOL_DEVELOPER')
    monkeypatch.setattr(edition, 'ROOT', tmp_path)
    (tmp_path / 'mega.local.json').write_text(config, encoding='utf-8')
    assert edition.developer_mode() is expected


def test_developer_opt_in_without_ui_stays_public(monkeypatch):
    monkeypatch.setattr(edition.importlib.util, 'find_spec', lambda name: None)
    assert not edition.developer_mode()


def test_public_reader_hides_developer_ui(monkeypatch, tmp_path):
    monkeypatch.delenv('MEGA_TOOL_DEVELOPER')
    monkeypatch.setattr(edition, 'ROOT', tmp_path)
    assert not edition.developer_mode()

    at = AppTest.from_file(str(APP))
    at.session_state['workspace'] = '审核与资料'
    at.run(timeout=30)
    assert not at.exception
    assert not at.error
    assert at.sidebar.radio(key='workspace').value == '德中对读'
    assert [option.split()[-1] for option in at.sidebar.radio(key='workspace').options] == [
        '德中对读', '页码索引', '版本比较', '术语分布', '原典问答',
    ]
    assert not at.sidebar.metric
    assert all(toggle.key != 'sampled_only' for toggle in at.toggle)
    assert any(item.label == '查看原页' and item.key.startswith('read_') for item in at.button)
    assert any(item.proto.label == '导出本组文本与来源' for item in at.get('download_button'))
    assert any('德文原文' in item.value for item in at.markdown)
    assert any('中文译文' in item.value for item in at.markdown)
    hidden_text = (
        '人工抽样标准与清单', '下载本轮抽样清单', '本轮建议核查', '核查理由',
        '对应已人工确认', '对应待确认', '原确认已过期', '自动对齐 · 待确认',
        '核验备注',
    )
    rendered = [str(getattr(element, 'proto', '')) for element in at]
    assert not any(text in element for text in hidden_text for element in rendered)


def test_developer_reader_keeps_review_status(monkeypatch):
    monkeypatch.setattr('paris.reviews.load_reviews', lambda: {})
    at = AppTest.from_file(str(APP)).run(timeout=30)
    assert not at.exception
    assert any('-badge[' in item.value and '对应待确认' in item.value for item in at.markdown)
