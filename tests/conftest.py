import pytest


@pytest.fixture(autouse=True)
def developer_edition(monkeypatch):
    monkeypatch.setenv('MEGA_TOOL_DEVELOPER', '1')
