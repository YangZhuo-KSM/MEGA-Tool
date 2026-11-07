"""Opt in to the developer edition in a source checkout."""
import importlib.util
import json
import os

from .corpus import ROOT


def developer_mode():
    enabled = os.environ.get('MEGA_TOOL_DEVELOPER') == '1'
    if not enabled:
        try:
            config = json.loads((ROOT / 'mega.local.json').read_text(encoding='utf-8'))
        except (OSError, ValueError):
            return False
        enabled = isinstance(config, dict) and config.get('developer') is True

    # Public archives omit the developer UI, even if an opt-in reaches them.
    return enabled and importlib.util.find_spec('paris.dev_ui') is not None
