"""四方向手势检测

按住手势激活键 + 鼠标移动，释放时根据累积方向判断手势。
"""

from mouser.config.schema import ActionConfig, DirectionGesturesConfig
from mouser.utils.constants import DEFAULT_GESTURE_THRESHOLD


class DirectionDetector:
    """方向手势检测器"""

    def __init__(self, threshold: int = DEFAULT_GESTURE_THRESHOLD):
        self.threshold = threshold
        self._accumulated_dx = 0
        self._accumulated_dy = 0
        self._directions: DirectionGesturesConfig | None = None

    def configure(self, directions: DirectionGesturesConfig, threshold: int = DEFAULT_GESTURE_THRESHOLD):
        self._directions = directions
        self.threshold = threshold

    def reset(self):
        self._accumulated_dx = 0
        self._accumulated_dy = 0

    def feed(self, dx: int, dy: int):
        self._accumulated_dx += dx
        self._accumulated_dy += dy

    def classify(self) -> ActionConfig | None:
        """根据累积移动判断方向并返回对应动作"""
        if not self._directions:
            return None

        adx = abs(self._accumulated_dx)
        ady = abs(self._accumulated_dy)

        if max(adx, ady) < self.threshold:
            return None

        if adx > ady:
            if self._accumulated_dx > 0:
                return self._directions.right
            else:
                return self._directions.left
        else:
            if self._accumulated_dy > 0:
                return self._directions.down
            else:
                return self._directions.up
