"""事件拦截器 - 桥接鼠标钩子和映射引擎

在钩子回调中快速决策是否抑制事件，
将需要处理的事件投递到工作队列异步执行动作。
"""

import queue
import threading

from loguru import logger

from mouser.gesture.detector import GestureDetector
from mouser.hooks.mouse_hook import MouseHook
from mouser.remap.engine import RemapEngine
from mouser.utils.constants import (
    WM_MOUSEMOVE,
    WM_MOUSEWHEEL,
    WM_MOUSEHWHEEL,
    WM_XBUTTONDOWN,
    WM_XBUTTONUP,
    WM_MBUTTONDOWN,
    WM_MBUTTONUP,
)


class Interceptor:
    """事件分发器：连接鼠标钩子、映射引擎和手势检测器"""

    def __init__(self, remap_engine: RemapEngine, gesture_detector: GestureDetector):
        self._engine = remap_engine
        self._gesture = gesture_detector
        self._hook = MouseHook(self._on_mouse_event)
        self._event_queue: queue.Queue = queue.Queue(maxsize=256)
        self._worker: threading.Thread | None = None
        self._running = False

    def start(self):
        self._running = True
        self._worker = threading.Thread(target=self._process_events, name="EventWorker", daemon=True)
        self._worker.start()
        self._hook.start()

    def stop(self):
        self._running = False
        self._hook.stop()
        self._event_queue.put(None)
        if self._worker and self._worker.is_alive():
            self._worker.join(timeout=2.0)

    def _on_mouse_event(self, msg_type: int, x: int, y: int, mouse_data: int, time: int) -> bool:
        """钩子回调 - 必须极快返回（<10ms）"""

        # 手势检测器可能拦截移动事件
        if self._gesture.is_capturing:
            if msg_type == WM_MOUSEMOVE:
                self._gesture.feed_move(x, y)
                return True
            # 手势激活按钮释放
            if msg_type == WM_XBUTTONUP or msg_type == WM_MBUTTONUP:
                if self._gesture.is_activation_button_up(msg_type, mouse_data):
                    self._enqueue(("gesture_end", x, y, mouse_data, time))
                    return True

        # 检查是否是手势激活按钮的按下
        if self._gesture.is_activation_button_down(msg_type, mouse_data):
            self._gesture.start_capture(x, y)
            self._enqueue(("gesture_start", x, y, mouse_data, time))
            return True

        # 普通按钮映射检查
        if msg_type in (WM_XBUTTONDOWN, WM_MBUTTONDOWN):
            if self._engine.should_suppress(msg_type, mouse_data):
                self._enqueue(("button_down", msg_type, mouse_data, x, y))
                return True

        if msg_type in (WM_XBUTTONUP, WM_MBUTTONUP):
            if self._engine.should_suppress(msg_type, mouse_data):
                return True

        # 滚轮事件（如果需要反转）
        if msg_type in (WM_MOUSEWHEEL, WM_MOUSEHWHEEL):
            # TODO: Phase 4 实现滚轮自定义
            pass

        return False

    def _enqueue(self, event):
        try:
            self._event_queue.put_nowait(event)
        except queue.Full:
            logger.warning("事件队列已满，丢弃事件")

    def _process_events(self):
        """工作线程：从队列取事件，执行映射动作"""
        while self._running:
            try:
                event = self._event_queue.get(timeout=0.5)
            except queue.Empty:
                continue

            if event is None:
                break

            try:
                self._handle_event(event)
            except Exception as e:
                logger.error(f"事件处理异常: {e}")

    def _handle_event(self, event):
        event_type = event[0]

        if event_type == "button_down":
            _, msg_type, mouse_data, x, y = event
            self._engine.process_button_down(msg_type, mouse_data)

        elif event_type == "gesture_start":
            pass  # 手势开始，等待后续移动和结束

        elif event_type == "gesture_end":
            _, x, y, mouse_data, time = event
            action = self._gesture.finalize()
            if action:
                from mouser.remap.actions import execute_action
                execute_action(action)
