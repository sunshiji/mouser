"""手势检测器 - 状态机管理方向和轨迹手势

状态: IDLE -> CAPTURING -> (方向识别 / 轨迹识别) -> 返回 IDLE
"""

from loguru import logger

from mouser.config.schema import ActionConfig, GestureConfig, TrajectoryConfig
from mouser.gesture.direction import DirectionDetector
from mouser.gesture.trajectory import TrajectoryRecognizer
from mouser.utils.constants import (
    WM_MBUTTONDOWN,
    WM_MBUTTONUP,
    WM_XBUTTONDOWN,
    WM_XBUTTONUP,
    XBUTTON1,
    XBUTTON2,
)


class GestureDetector:
    """手势检测状态机"""

    def __init__(self):
        self._state = "IDLE"
        self._activation_button: str = "xbutton1"
        self._last_x: int = 0
        self._last_y: int = 0
        self._points: list[tuple[float, float]] = []
        self._direction = DirectionDetector()
        self._trajectory = TrajectoryRecognizer()
        self._trajectory_actions: dict[str, ActionConfig] = {}
        self._enabled = True

    @property
    def is_capturing(self) -> bool:
        return self._state == "CAPTURING"

    @property
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool):
        self._enabled = value

    def configure(self, config: GestureConfig):
        """使用配置更新手势检测器"""
        self._activation_button = config.activation_button
        self._direction.configure(config.directions, config.direction_threshold)

        self._trajectory.clear_templates()
        self._trajectory_actions.clear()
        for traj in config.trajectories:
            if traj.template:
                points = [(p[0], p[1]) for p in traj.template]
                self._trajectory.add_template(traj.name, points)
                self._trajectory_actions[traj.name] = traj.action

    def is_activation_button_down(self, msg_type: int, mouse_data: int) -> bool:
        """检查是否为手势激活按钮按下"""
        if not self._enabled:
            return False
        return self._match_button(msg_type, mouse_data, down=True)

    def is_activation_button_up(self, msg_type: int, mouse_data: int) -> bool:
        """检查是否为手势激活按钮释放"""
        return self._match_button(msg_type, mouse_data, down=False)

    def _match_button(self, msg_type: int, mouse_data: int, down: bool) -> bool:
        btn = self._activation_button.lower()
        if btn == "xbutton1":
            expected_msg = WM_XBUTTONDOWN if down else WM_XBUTTONUP
            return msg_type == expected_msg and mouse_data == XBUTTON1
        elif btn == "xbutton2":
            expected_msg = WM_XBUTTONDOWN if down else WM_XBUTTONUP
            return msg_type == expected_msg and mouse_data == XBUTTON2
        elif btn == "middle":
            expected_msg = WM_MBUTTONDOWN if down else WM_MBUTTONUP
            return msg_type == expected_msg
        return False

    def start_capture(self, x: int, y: int):
        """开始捕获手势"""
        self._state = "CAPTURING"
        self._last_x = x
        self._last_y = y
        self._points = [(float(x), float(y))]
        self._direction.reset()
        logger.debug("手势捕获开始")

    def feed_move(self, x: int, y: int):
        """喂入鼠标移动数据"""
        if self._state != "CAPTURING":
            return
        dx = x - self._last_x
        dy = y - self._last_y
        self._last_x = x
        self._last_y = y
        self._direction.feed(dx, dy)
        self._points.append((float(x), float(y)))

    def finalize(self) -> ActionConfig | None:
        """手势结束，识别并返回动作"""
        self._state = "IDLE"

        # 先尝试方向手势（简单快速）
        action = self._direction.classify()
        if action:
            logger.debug("识别为方向手势")
            return action

        # 再尝试轨迹手势（需要足够的点）
        if len(self._points) >= 10 and self._trajectory.templates:
            name, score = self._trajectory.recognize(self._points)
            if name:
                logger.debug(f"识别为轨迹手势: {name} (置信度: {score:.2f})")
                return self._trajectory_actions.get(name)

        logger.debug("手势未识别")
        return None

    def cancel(self):
        """取消当前手势捕获"""
        self._state = "IDLE"
        self._points.clear()
        self._direction.reset()
