"""前台窗口监控 - 检测当前活动应用并触发配置切换"""

import threading
import time

import ctypes
import ctypes.wintypes as wintypes
import psutil
from loguru import logger

from mouser.config.manager import ConfigManager
from mouser.utils.constants import APP_MONITOR_INTERVAL

user32 = ctypes.WinDLL("user32", use_last_error=True)


class AppMonitor:
    """轮询前台窗口，当活动应用变化时触发配置切换"""

    def __init__(self, config_manager: ConfigManager):
        self._config_manager = config_manager
        self._current_process: str = ""
        self._running = False
        self._thread: threading.Thread | None = None

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._poll_loop, name="AppMonitor", daemon=True)
        self._thread.start()
        logger.info("应用监控已启动")

    def stop(self):
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        logger.info("应用监控已停止")

    def _poll_loop(self):
        while self._running:
            try:
                app = self._get_foreground_app()
                if app and app != self._current_process:
                    self._current_process = app
                    self._config_manager.switch_for_app(app)
            except Exception as e:
                logger.debug(f"应用监控异常: {e}")
            time.sleep(APP_MONITOR_INTERVAL)

    def _get_foreground_app(self) -> str:
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return ""

        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))

        try:
            proc = psutil.Process(pid.value)
            return proc.name().lower()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return ""

    @property
    def current_app(self) -> str:
        return self._current_process
