"""灵敏度调整 - 通过 Windows API 调整鼠标速度"""

import ctypes
from loguru import logger

user32 = ctypes.WinDLL("user32", use_last_error=True)

SPI_GETMOUSESPEED = 0x0070
SPI_SETMOUSESPEED = 0x0071
SPIF_SENDCHANGE = 0x0002


class SensitivityManager:
    """通过 Windows SystemParametersInfo 管理鼠标灵敏度"""

    def __init__(self):
        self._original_speed: int | None = None

    def get_current_speed(self) -> int:
        speed = ctypes.c_int()
        user32.SystemParametersInfoW(SPI_GETMOUSESPEED, 0, ctypes.byref(speed), 0)
        return speed.value

    def set_speed(self, speed: int):
        speed = max(1, min(20, speed))
        user32.SystemParametersInfoW(SPI_SETMOUSESPEED, 0, speed, SPIF_SENDCHANGE)

    def apply_multiplier(self, multiplier: float):
        """应用灵敏度倍率（相对于系统原始速度）"""
        if self._original_speed is None:
            self._original_speed = self.get_current_speed()

        new_speed = int(self._original_speed * multiplier)
        new_speed = max(1, min(20, new_speed))
        self.set_speed(new_speed)
        logger.debug(f"灵敏度设置: {self._original_speed} -> {new_speed} (x{multiplier})")

    def restore(self):
        """恢复原始鼠标速度"""
        if self._original_speed is not None:
            self.set_speed(self._original_speed)
            logger.debug(f"灵敏度已恢复: {self._original_speed}")
            self._original_speed = None

    def save_original(self):
        """保存当前系统鼠标速度"""
        self._original_speed = self.get_current_speed()
