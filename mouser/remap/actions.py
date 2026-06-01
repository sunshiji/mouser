"""动作定义和执行

支持的动作类型:
- key: 模拟按键（支持组合键如 ctrl+shift+z）
- mouse: 模拟鼠标点击
- launch: 启动程序
- media: 媒体控制
- disabled: 抑制按钮不做任何事
"""

import subprocess
import ctypes
import ctypes.wintypes as wintypes
from ctypes import Structure, Union, c_ulong, sizeof

from pynput.keyboard import Controller as KeyboardController, Key, KeyCode
from loguru import logger

from mouser.utils.constants import INJECTED_EXTRA_INFO

keyboard = KeyboardController()

# SendInput 相关结构定义
INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040
MOUSEEVENTF_WHEEL = 0x0800


class MOUSEINPUT(Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(c_ulong)),
    ]


class KEYBDINPUT(Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(c_ulong)),
    ]


class INPUT_UNION(Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT)]


class INPUT(Structure):
    _fields_ = [("type", wintypes.DWORD), ("union", INPUT_UNION)]


user32 = ctypes.WinDLL("user32", use_last_error=True)

# 修饰键映射
MODIFIER_MAP = {
    "ctrl": Key.ctrl_l,
    "shift": Key.shift_l,
    "alt": Key.alt_l,
    "win": Key.cmd,
    "super": Key.cmd,
}

# 特殊键映射
SPECIAL_KEY_MAP = {
    "tab": Key.tab,
    "enter": Key.enter,
    "escape": Key.esc,
    "esc": Key.esc,
    "space": Key.space,
    "backspace": Key.backspace,
    "delete": Key.delete,
    "home": Key.home,
    "end": Key.end,
    "pageup": Key.page_up,
    "pagedown": Key.page_down,
    "up": Key.up,
    "down": Key.down,
    "left": Key.left,
    "right": Key.right,
    "f1": Key.f1, "f2": Key.f2, "f3": Key.f3, "f4": Key.f4,
    "f5": Key.f5, "f6": Key.f6, "f7": Key.f7, "f8": Key.f8,
    "f9": Key.f9, "f10": Key.f10, "f11": Key.f11, "f12": Key.f12,
    "insert": Key.insert,
    "printscreen": Key.print_screen,
    "pause": Key.pause,
    "capslock": Key.caps_lock,
    "numlock": Key.num_lock,
    "scrolllock": Key.scroll_lock,
    "menu": Key.menu,
}

# 媒体键
MEDIA_KEY_MAP = {
    "play_pause": Key.media_play_pause,
    "next": Key.media_next,
    "prev": Key.media_previous,
    "volume_up": Key.media_volume_up,
    "volume_down": Key.media_volume_down,
    "mute": Key.media_volume_mute,
}


def parse_key_combo(key_str: str) -> tuple[list, Key | KeyCode]:
    """解析按键组合字符串，如 'ctrl+shift+z'"""
    parts = [p.strip().lower() for p in key_str.split("+")]
    modifiers = []
    main_key = None

    for part in parts:
        if part in MODIFIER_MAP:
            modifiers.append(MODIFIER_MAP[part])
        elif part in SPECIAL_KEY_MAP:
            main_key = SPECIAL_KEY_MAP[part]
        elif len(part) == 1:
            main_key = KeyCode.from_char(part)
        else:
            logger.warning(f"无法识别的按键: {part}")
            main_key = KeyCode.from_char(part[0]) if part else None

    return modifiers, main_key


def execute_action(action_config) -> bool:
    """执行动作配置，返回是否成功"""
    action_type = action_config.action

    if action_type == "disabled":
        return True

    if action_type == "key":
        return _execute_key(action_config.key)

    if action_type == "mouse":
        return _execute_mouse_click(action_config.key)

    if action_type == "launch":
        return _execute_launch(action_config.path)

    if action_type == "media":
        return _execute_media(action_config.key)

    logger.warning(f"未知动作类型: {action_type}")
    return False


def _execute_key(key_str: str | None) -> bool:
    if not key_str:
        return False
    try:
        modifiers, main_key = parse_key_combo(key_str)
        for mod in modifiers:
            keyboard.press(mod)
        if main_key:
            keyboard.press(main_key)
            keyboard.release(main_key)
        for mod in reversed(modifiers):
            keyboard.release(mod)
        return True
    except Exception as e:
        logger.error(f"按键模拟失败 '{key_str}': {e}")
        return False


def _execute_mouse_click(click_type: str | None) -> bool:
    if not click_type:
        return False
    try:
        extra = c_ulong(INJECTED_EXTRA_INFO)
        extra_ptr = ctypes.pointer(extra)

        if click_type == "left_click":
            flags_down, flags_up = MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP
        elif click_type == "right_click":
            flags_down, flags_up = MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP
        elif click_type == "middle_click":
            flags_down, flags_up = MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP
        else:
            return False

        inp_down = INPUT()
        inp_down.type = INPUT_MOUSE
        inp_down.union.mi.dwFlags = flags_down
        inp_down.union.mi.dwExtraInfo = extra_ptr

        inp_up = INPUT()
        inp_up.type = INPUT_MOUSE
        inp_up.union.mi.dwFlags = flags_up
        inp_up.union.mi.dwExtraInfo = extra_ptr

        inputs = (INPUT * 2)(inp_down, inp_up)
        user32.SendInput(2, inputs, sizeof(INPUT))
        return True
    except Exception as e:
        logger.error(f"鼠标模拟失败 '{click_type}': {e}")
        return False


def _execute_launch(path: str | None) -> bool:
    if not path:
        return False
    try:
        subprocess.Popen(path, shell=True)
        return True
    except Exception as e:
        logger.error(f"启动程序失败 '{path}': {e}")
        return False


def _execute_media(media_key: str | None) -> bool:
    if not media_key or media_key not in MEDIA_KEY_MAP:
        return False
    try:
        key = MEDIA_KEY_MAP[media_key]
        keyboard.press(key)
        keyboard.release(key)
        return True
    except Exception as e:
        logger.error(f"媒体键模拟失败 '{media_key}': {e}")
        return False
