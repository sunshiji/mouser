"""配置管理器单元测试"""

import tempfile
from pathlib import Path

import pytest
import yaml

from mouser.config.manager import ConfigManager
from mouser.config.schema import ProfileConfig, ProfileInfo, ActionConfig


class TestConfigManager:
    def test_creates_default_on_empty_dir(self, tmp_path):
        cm = ConfigManager(config_dir=tmp_path)
        assert "Default" in cm.profiles
        assert cm.active_profile.profile.name == "Default"

    def test_load_yaml_profile(self, tmp_path):
        data = {
            "profile": {"name": "Test", "description": "Test profile"},
            "buttons": {"xbutton1": {"action": "key", "key": "ctrl+c"}},
        }
        with open(tmp_path / "test.yaml", "w") as f:
            yaml.dump(data, f)

        cm = ConfigManager(config_dir=tmp_path)
        assert "Test" in cm.profiles
        assert cm.profiles["Test"].buttons["xbutton1"].key == "ctrl+c"

    def test_activate_profile(self, tmp_path):
        cm = ConfigManager(config_dir=tmp_path)
        p = ProfileConfig(profile=ProfileInfo(name="Second"))
        cm.save_profile(p)
        cm._profiles["Second"] = p

        assert cm.activate("Second") is True
        assert cm.active_profile.profile.name == "Second"

    def test_activate_nonexistent_profile(self, tmp_path):
        cm = ConfigManager(config_dir=tmp_path)
        assert cm.activate("NonExistent") is False

    def test_switch_for_app(self, tmp_path):
        from mouser.config.schema import AppMatchConfig
        data = {
            "profile": {"name": "Browser"},
            "applications": [{"process": "chrome.exe"}],
            "buttons": {"xbutton1": {"action": "key", "key": "ctrl+t"}},
        }
        with open(tmp_path / "browser.yaml", "w") as f:
            yaml.dump(data, f)

        cm = ConfigManager(config_dir=tmp_path)
        cm.switch_for_app("chrome.exe")
        assert cm.active_profile.profile.name == "Browser"

    def test_switch_for_unknown_app_uses_default(self, tmp_path):
        from mouser.config.schema import AppMatchConfig
        # Create Default profile
        default_data = {
            "profile": {"name": "Default", "description": "Default"},
            "buttons": {},
        }
        with open(tmp_path / "default.yaml", "w") as f:
            yaml.dump(default_data, f)

        data = {
            "profile": {"name": "Browser"},
            "applications": [{"process": "chrome.exe"}],
            "buttons": {},
        }
        with open(tmp_path / "browser.yaml", "w") as f:
            yaml.dump(data, f)

        cm = ConfigManager(config_dir=tmp_path)
        cm.switch_for_app("chrome.exe")
        assert cm.active_profile.profile.name == "Browser"

        cm.switch_for_app("notepad.exe")
        assert cm.active_profile.profile.name == "Default"

    def test_delete_profile(self, tmp_path):
        cm = ConfigManager(config_dir=tmp_path)
        p = ProfileConfig(profile=ProfileInfo(name="ToDelete"))
        cm.save_profile(p)

        assert cm.delete_profile("ToDelete") is True
        assert "ToDelete" not in cm.profiles

    def test_cannot_delete_default(self, tmp_path):
        cm = ConfigManager(config_dir=tmp_path)
        assert cm.delete_profile("Default") is False
