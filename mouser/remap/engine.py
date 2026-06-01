"""映射引擎 - 根据当前配置决定按钮事件的动作"""

import threading

from loguru import logger

from mouser.config.schema import ActionConfig, ProfileConfig
from mouser.remap.actions import execute_action
from mouser.utils.constants import (
    WM_XBUTTONDOWN,
    WM_XBUTTONUP,
    WM_MBUTTONDOWN,
    WM_MBUTTONUP,
    XBUTTON1,
    XBUTTON2,
)


class RemapEngine:
    """映射引擎：维护当前配置的快速查找表，处理按钮事件"""

    def __init__(self):
        self._button_map: dict[tuple[int, int], ActionConfig] = {}
        self._lock = threading.Lock()
        self._enabled = True

    @property
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool):
        self._enabled = value
        logger.info(f"映射引擎 {'启用' if value else '禁用'}")

    def update_profile(self, profile: ProfileConfig):
        """根据新配置更新查找表（原子操作）"""
        new_map: dict[tuple[int, int], ActionConfig] = {}

        for btn_name, action in profile.buttons.items():
            key = self._button_name_to_key(btn_name)
            if key:
                new_map[key] = action

        with self._lock:
            self._button_map = new_map

        logger.debug(f"映射表已更新: {len(new_map)} 条规则")

    def _button_name_to_key(self, name: str) -> tuple[int, int] | None:
        """将按钮名称转为 (msg_type, data) 查找键"""
        name = name.lower()
        if name == "xbutton1":
            return (WM_XBUTTONDOWN, XBUTTON1)
        elif name == "xbutton2":
            return (WM_XBUTTONDOWN, XBUTTON2)
        elif name == "middle":
            return (WM_MBUTTONDOWN, 0)
        return None

    def should_suppress(self, msg_type: int, mouse_data: int) -> bool:
        """快速判断是否应抑制此事件（在钩子回调中调用，必须极快）"""
        if not self._enabled:
            return False

        # 对 button-up 事件，也需要抑制（如果对应的 down 被映射了）
        if msg_type == WM_XBUTTONUP:
            down_key = (WM_XBUTTONDOWN, mouse_data)
            return down_key in self._button_map
        if msg_type == WM_MBUTTONUP:
            down_key = (WM_MBUTTONDOWN, 0)
            return down_key in self._button_map

        key = (msg_type, mouse_data if msg_type == WM_XBUTTONDOWN else 0)
        return key in self._button_map

    def process_button_down(self, msg_type: int, mouse_data: int) -> bool:
        """处理按钮按下事件，执行映射动作。返回是否已处理。"""
        if not self._enabled:
            return False

        key = (msg_type, mouse_data if msg_type == WM_XBUTTONDOWN else 0)
        action = self._button_map.get(key)

        if action:
            execute_action(action)
            return True
        return False

    def get_action(self, msg_type: int, mouse_data: int) -> ActionConfig | None:
        """获取按钮对应的动作配置"""
        key = (msg_type, mouse_data if msg_type == WM_XBUTTONDOWN else 0)
        return self._button_map.get(key)
