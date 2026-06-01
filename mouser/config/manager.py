"""配置管理器 - 加载/保存/切换 YAML 配置"""

import os
import threading
from pathlib import Path

import yaml
from loguru import logger

from mouser.config.defaults import create_default_profile
from mouser.config.schema import ProfileConfig


class ConfigManager:
    def __init__(self, config_dir: str | Path | None = None):
        if config_dir is None:
            config_dir = Path(__file__).parent.parent.parent / "configs"
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(parents=True, exist_ok=True)

        self._profiles: dict[str, ProfileConfig] = {}
        self._active_profile: ProfileConfig | None = None
        self._lock = threading.Lock()
        self._listeners: list = []

        self._load_all()

    @property
    def active_profile(self) -> ProfileConfig:
        with self._lock:
            return self._active_profile

    @property
    def profiles(self) -> dict[str, ProfileConfig]:
        return dict(self._profiles)

    def _load_all(self):
        yaml_files = list(self.config_dir.glob("*.yaml")) + list(
            self.config_dir.glob("*.yml")
        )

        if not yaml_files:
            default = create_default_profile()
            self.save_profile(default)
            self._profiles["Default"] = default
        else:
            for f in yaml_files:
                try:
                    profile = self._load_file(f)
                    self._profiles[profile.profile.name] = profile
                except Exception as e:
                    logger.error(f"加载配置失败 {f}: {e}")

        if "Default" in self._profiles:
            self._active_profile = self._profiles["Default"]
        elif self._profiles:
            self._active_profile = next(iter(self._profiles.values()))

        logger.info(f"已加载 {len(self._profiles)} 个配置，当前: {self._active_profile.profile.name}")

    def _load_file(self, path: Path) -> ProfileConfig:
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        return ProfileConfig(**data)

    def save_profile(self, profile: ProfileConfig):
        filename = profile.profile.name.lower().replace(" ", "_") + ".yaml"
        path = self.config_dir / filename
        data = profile.model_dump(exclude_none=True)
        tmp_path = path.with_suffix(".tmp")
        with open(tmp_path, "w", encoding="utf-8") as f:
            yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
        os.replace(tmp_path, path)
        self._profiles[profile.profile.name] = profile
        logger.debug(f"已保存配置: {profile.profile.name}")

    def delete_profile(self, name: str) -> bool:
        if name not in self._profiles or name == "Default":
            return False
        filename = name.lower().replace(" ", "_") + ".yaml"
        path = self.config_dir / filename
        if path.exists():
            path.unlink()
        del self._profiles[name]
        if self._active_profile and self._active_profile.profile.name == name:
            self.activate("Default")
        return True

    def activate(self, name: str) -> bool:
        with self._lock:
            if name in self._profiles:
                self._active_profile = self._profiles[name]
                logger.info(f"切换配置: {name}")
                self._notify_listeners()
                return True
        return False

    def switch_for_app(self, process_name: str) -> bool:
        process_name = process_name.lower()
        for profile in self._profiles.values():
            for app in profile.applications:
                if app.process and app.process.lower() == process_name:
                    return self.activate(profile.profile.name)
                if app.window_title_contains:
                    pass  # window title matching handled elsewhere
        if self._active_profile and self._active_profile.profile.name != "Default":
            if "Default" in self._profiles:
                return self.activate("Default")
        return False

    def add_listener(self, callback):
        self._listeners.append(callback)

    def _notify_listeners(self):
        for cb in self._listeners:
            try:
                cb(self._active_profile)
            except Exception as e:
                logger.error(f"配置监听回调错误: {e}")

    def reload(self):
        self._profiles.clear()
        self._load_all()
