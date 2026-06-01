"""系统托盘图标"""

import webbrowser
import threading
from PIL import Image, ImageDraw
import pystray
from loguru import logger

from mouser.utils.constants import WEB_PORT


def _create_icon_image() -> Image.Image:
    """生成一个简单的鼠标图标"""
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # 鼠标形状
    draw.rounded_rectangle([12, 8, 52, 56], radius=12, fill=(70, 130, 230), outline=(40, 90, 180), width=2)
    # 中键线
    draw.line([32, 8, 32, 30], fill=(255, 255, 255), width=2)
    # 滚轮
    draw.ellipse([28, 14, 36, 24], fill=(200, 220, 255))
    return img


class TrayIcon:
    """系统托盘图标管理"""

    def __init__(self, on_toggle=None, on_exit=None):
        self._on_toggle = on_toggle
        self._on_exit = on_exit
        self._icon: pystray.Icon | None = None
        self._enabled = True

    def _build_menu(self):
        return pystray.Menu(
            pystray.MenuItem(
                lambda item: "禁用映射" if self._enabled else "启用映射",
                self._toggle,
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("打开设置", self._open_settings),
            pystray.MenuItem("重新加载配置", self._reload),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("退出", self._exit),
        )

    def _toggle(self, icon, item):
        self._enabled = not self._enabled
        if self._on_toggle:
            self._on_toggle(self._enabled)
        icon.notify(
            "映射已启用" if self._enabled else "映射已禁用",
            "Mouser",
        )

    def _open_settings(self, icon, item):
        webbrowser.open(f"http://127.0.0.1:{WEB_PORT}")

    def _reload(self, icon, item):
        icon.notify("配置已重新加载", "Mouser")

    def _exit(self, icon, item):
        if self._on_exit:
            self._on_exit()
        icon.stop()

    def run(self):
        """阻塞运行托盘图标（应在主线程调用）"""
        image = _create_icon_image()
        self._icon = pystray.Icon(
            "mouser",
            image,
            "Mouser - 鼠标重映射",
            menu=self._build_menu(),
        )
        logger.info("系统托盘已启动")
        self._icon.run()

    def stop(self):
        if self._icon:
            self._icon.stop()

    def notify(self, message: str, title: str = "Mouser"):
        if self._icon:
            self._icon.notify(message, title)

    def set_reload_callback(self, callback):
        self._reload_callback = callback

    def _reload(self, icon, item):
        if hasattr(self, "_reload_callback") and self._reload_callback:
            self._reload_callback()
        icon.notify("配置已重新加载", "Mouser")
