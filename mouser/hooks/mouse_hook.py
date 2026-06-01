"""Windows 底层鼠标钩子 (WH_MOUSE_LL)

使用 ctypes 安装全局鼠标钩子，在独立线程中运行消息泵。
回调必须在 10ms 内返回，否则 Windows 会移除钩子。
"""

import ctypes
import ctypes.wintypes as wintypes
import threading
from collections.abc import Callable
from ctypes import CFUNCTYPE, POINTER, Structure, byref, c_int

from loguru import logger

from mouser.utils.constants import INJECTED_EXTRA_INFO, WH_MOUSE_LL

user32 = ctypes.WinDLL("user32", use_last_error=True)

HOOKPROC = CFUNCTYPE(ctypes.c_long, c_int, wintypes.WPARAM, ctypes.c_void_p)


class MSLLHOOKSTRUCT(Structure):
    _fields_ = [
        ("pt", wintypes.POINT),
        ("mouseData", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class MouseHook:
    """底层鼠标钩子，拦截所有鼠标事件。

    callback 签名: (msg_type: int, x: int, y: int, mouse_data: int, time: int) -> bool
    返回 True 表示抑制事件，False 表示传递。
    """

    def __init__(self, callback: Callable[[int, int, int, int, int], bool]):
        self._callback = callback
        self._hook_id = None
        self._thread: threading.Thread | None = None
        self._thread_id: int | None = None
        self._running = False
        self._hook_proc = HOOKPROC(self._low_level_handler)

    def _low_level_handler(self, nCode: int, wParam: int, lParam: int) -> int:
        if nCode >= 0 and lParam:
            data = ctypes.cast(lParam, POINTER(MSLLHOOKSTRUCT)).contents

            # 跳过我们自己注入的事件，防止无限循环
            try:
                if data.dwExtraInfo and data.dwExtraInfo.contents.value == INJECTED_EXTRA_INFO:
                    return user32.CallNextHookEx(self._hook_id, nCode, wParam, lParam)
            except (ValueError, OSError):
                pass

            # 从 mouseData 高位字提取额外信息（X按钮编号 或 滚轮增量）
            mouse_data = (data.mouseData >> 16) & 0xFFFF

            try:
                suppress = self._callback(
                    wParam,
                    data.pt.x,
                    data.pt.y,
                    mouse_data,
                    data.time,
                )
                if suppress:
                    return 1
            except Exception as e:
                logger.error(f"钩子回调异常: {e}")

        return user32.CallNextHookEx(self._hook_id, nCode, wParam, lParam)

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run, name="MouseHookThread", daemon=True)
        self._thread.start()
        logger.info("鼠标钩子线程已启动")

    def _run(self):
        self._thread_id = ctypes.windll.kernel32.GetCurrentThreadId()

        self._hook_id = user32.SetWindowsHookExW(
            WH_MOUSE_LL,
            self._hook_proc,
            None,
            0,
        )
        if not self._hook_id:
            error = ctypes.get_last_error()
            logger.error(f"安装鼠标钩子失败，错误码: {error}")
            self._running = False
            return

        logger.info(f"鼠标钩子已安装 (hook_id={self._hook_id})")

        msg = wintypes.MSG()
        while self._running:
            result = user32.GetMessageW(byref(msg), None, 0, 0)
            if result == 0 or result == -1:
                break
            user32.TranslateMessage(byref(msg))
            user32.DispatchMessageW(byref(msg))

        self._unhook()

    def stop(self):
        if not self._running:
            return
        self._running = False
        if self._thread_id:
            user32.PostThreadMessageW(self._thread_id, 0x0012, 0, 0)  # WM_QUIT
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        logger.info("鼠标钩子已停止")

    def _unhook(self):
        if self._hook_id:
            user32.UnhookWindowsHookEx(self._hook_id)
            self._hook_id = None

    @property
    def is_running(self) -> bool:
        return self._running and self._thread is not None and self._thread.is_alive()
