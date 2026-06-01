"""映射引擎单元测试"""

import pytest
from mouser.config.schema import ActionConfig, ProfileConfig, ProfileInfo
from mouser.remap.engine import RemapEngine
from mouser.utils.constants import WM_XBUTTONDOWN, WM_XBUTTONUP, WM_MBUTTONDOWN, XBUTTON1, XBUTTON2


def make_profile(buttons: dict) -> ProfileConfig:
    btn_configs = {k: ActionConfig(**v) for k, v in buttons.items()}
    return ProfileConfig(
        profile=ProfileInfo(name="Test"),
        buttons=btn_configs,
    )


class TestRemapEngine:
    def test_should_suppress_mapped_button(self):
        engine = RemapEngine()
        profile = make_profile({"xbutton1": {"action": "key", "key": "ctrl+z"}})
        engine.update_profile(profile)

        assert engine.should_suppress(WM_XBUTTONDOWN, XBUTTON1) is True
        assert engine.should_suppress(WM_XBUTTONUP, XBUTTON1) is True

    def test_should_not_suppress_unmapped_button(self):
        engine = RemapEngine()
        profile = make_profile({"xbutton1": {"action": "key", "key": "ctrl+z"}})
        engine.update_profile(profile)

        assert engine.should_suppress(WM_XBUTTONDOWN, XBUTTON2) is False

    def test_disabled_engine_suppresses_nothing(self):
        engine = RemapEngine()
        profile = make_profile({"xbutton1": {"action": "key", "key": "ctrl+z"}})
        engine.update_profile(profile)
        engine.enabled = False

        assert engine.should_suppress(WM_XBUTTONDOWN, XBUTTON1) is False

    def test_middle_button_mapping(self):
        engine = RemapEngine()
        profile = make_profile({"middle": {"action": "key", "key": "ctrl+w"}})
        engine.update_profile(profile)

        assert engine.should_suppress(WM_MBUTTONDOWN, 0) is True

    def test_get_action(self):
        engine = RemapEngine()
        profile = make_profile({"xbutton2": {"action": "launch", "path": "notepad.exe"}})
        engine.update_profile(profile)

        action = engine.get_action(WM_XBUTTONDOWN, XBUTTON2)
        assert action is not None
        assert action.action == "launch"
        assert action.path == "notepad.exe"

    def test_empty_profile(self):
        engine = RemapEngine()
        profile = make_profile({})
        engine.update_profile(profile)

        assert engine.should_suppress(WM_XBUTTONDOWN, XBUTTON1) is False
        assert engine.should_suppress(WM_XBUTTONDOWN, XBUTTON2) is False
