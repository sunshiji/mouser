"""应用编排器 - 启动和管理所有子系统"""

import signal
import sys
import threading

from loguru import logger

from mouser.appswitch.monitor import AppMonitor
from mouser.config.manager import ConfigManager
from mouser.gesture.detector import GestureDetector
from mouser.hooks.interceptor import Interceptor
from mouser.remap.engine import RemapEngine
from mouser.remap.sensitivity import SensitivityManager
from mouser.tray.icon import TrayIcon
from mouser.utils.constants import WEB_PORT


class Application:
    """Mouser 应用主控"""

    def __init__(self):
        self._config_manager = ConfigManager()
        self._remap_engine = RemapEngine()
        self._gesture_detector = GestureDetector()
        self._sensitivity = SensitivityManager()
        self._interceptor = Interceptor(self._remap_engine, self._gesture_detector)
        self._app_monitor = AppMonitor(self._config_manager)
        self._tray: TrayIcon | None = None
        self._web_thread: threading.Thread | None = None

    def start(self):
        """启动所有子系统"""
        logger.info("Mouser 启动中...")

        # 保存系统原始灵敏度
        self._sensitivity.save_original()

        # 加载初始配置
        self._apply_profile(self._config_manager.active_profile)

        # 监听配置变更
        self._config_manager.add_listener(self._on_profile_change)

        # 启动事件拦截器（包含钩子线程和工作线程）
        self._interceptor.start()

        # 启动应用监控
        self._app_monitor.start()

        # 启动 Web 服务器
        self._start_web_server()

        # 启动系统托盘（阻塞主线程）
        self._tray = TrayIcon(
            on_toggle=self._on_toggle,
            on_exit=self._shutdown,
        )
        self._tray.set_reload_callback(self._reload_config)

        logger.info("Mouser 已就绪")
        self._tray.run()

    def _apply_profile(self, profile):
        """应用配置到各子系统"""
        self._remap_engine.update_profile(profile)
        self._gesture_detector.configure(profile.gestures)
        if profile.sensitivity.enabled:
            self._sensitivity.apply_multiplier(profile.sensitivity.multiplier)

    def _on_profile_change(self, profile):
        """配置切换回调"""
        self._apply_profile(profile)

    def _on_toggle(self, enabled: bool):
        """启用/禁用映射"""
        self._remap_engine.enabled = enabled
        self._gesture_detector.enabled = enabled

    def _reload_config(self):
        """重新加载配置文件"""
        self._config_manager.reload()
        self._apply_profile(self._config_manager.active_profile)

    def _start_web_server(self):
        """在后台线程启动 FastAPI Web 服务器"""
        def run_server():
            try:
                import uvicorn
                from mouser.web.server import create_app

                app = create_app(self._config_manager, self._remap_engine, self._gesture_detector)
                uvicorn.run(app, host="127.0.0.1", port=WEB_PORT, log_level="warning")
            except Exception as e:
                logger.error(f"Web 服务器启动失败: {e}")

        self._web_thread = threading.Thread(target=run_server, name="WebServer", daemon=True)
        self._web_thread.start()
        logger.info(f"Web UI: http://127.0.0.1:{WEB_PORT}")

    def _shutdown(self):
        """优雅关闭所有子系统"""
        logger.info("Mouser 关闭中...")
        self._interceptor.stop()
        self._app_monitor.stop()
        self._sensitivity.restore()
        logger.info("Mouser 已退出")


def main():
    app = Application()
    try:
        app.start()
    except KeyboardInterrupt:
        app._shutdown()
    except Exception as e:
        logger.error(f"启动失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
