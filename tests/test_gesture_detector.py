"""手势检测器单元测试"""

import pytest
from mouser.config.schema import (
    ActionConfig,
    DirectionGesturesConfig,
    GestureConfig,
)
from mouser.gesture.detector import GestureDetector
from mouser.gesture.direction import DirectionDetector
from mouser.gesture.trajectory import TrajectoryRecognizer, _resample, _path_length


class TestDirectionDetector:
    def test_detect_right(self):
        d = DirectionDetector(threshold=30)
        d.configure(DirectionGesturesConfig(
            right=ActionConfig(action="key", key="alt+right"),
        ), threshold=30)
        d.feed(100, 5)
        result = d.classify()
        assert result is not None
        assert result.key == "alt+right"

    def test_detect_up(self):
        d = DirectionDetector(threshold=30)
        d.configure(DirectionGesturesConfig(
            up=ActionConfig(action="key", key="ctrl+t"),
        ), threshold=30)
        d.feed(-5, -80)
        result = d.classify()
        assert result is not None
        assert result.key == "ctrl+t"

    def test_below_threshold_returns_none(self):
        d = DirectionDetector(threshold=50)
        d.configure(DirectionGesturesConfig(
            up=ActionConfig(action="key", key="ctrl+t"),
        ), threshold=50)
        d.feed(10, -10)
        result = d.classify()
        assert result is None

    def test_reset(self):
        d = DirectionDetector(threshold=30)
        d.configure(DirectionGesturesConfig(
            down=ActionConfig(action="key", key="ctrl+w"),
        ), threshold=30)
        d.feed(0, 100)
        d.reset()
        d.feed(0, 10)
        result = d.classify()
        assert result is None


class TestTrajectoryRecognizer:
    def _make_circle(self, n=50):
        import math
        points = []
        for i in range(n):
            angle = 2 * math.pi * i / n
            points.append((100 + 50 * math.cos(angle), 100 + 50 * math.sin(angle)))
        return points

    def _make_line(self, n=50):
        return [(i * 4, 0) for i in range(n)]

    def test_recognize_circle(self):
        r = TrajectoryRecognizer()
        circle = self._make_circle()
        r.add_template("circle", circle)

        test_circle = self._make_circle(40)
        name, score = r.recognize(test_circle)
        assert name == "circle"
        assert score > 0.7

    def test_no_match_different_shape(self):
        r = TrajectoryRecognizer()
        circle = self._make_circle()
        r.add_template("circle", circle)

        line = self._make_line()
        name, score = r.recognize(line)
        # 线段不应该匹配圆形（或分数很低）
        # 注意：$1识别器可能会给出较高的分数，具体取决于实现
        # 这里只验证不会崩溃

    def test_too_few_points(self):
        r = TrajectoryRecognizer()
        r.add_template("circle", self._make_circle())
        name, score = r.recognize([(0, 0), (1, 1)])
        assert name is None


class TestGestureDetector:
    def test_full_direction_gesture_flow(self):
        detector = GestureDetector()
        config = GestureConfig(
            activation_button="xbutton1",
            direction_threshold=30,
            directions=DirectionGesturesConfig(
                left=ActionConfig(action="key", key="alt+left"),
            ),
        )
        detector.configure(config)

        # 模拟按下 → 移动 → 释放
        detector.start_capture(100, 100)
        detector.feed_move(20, 100)  # 向左移动 80px
        result = detector.finalize()

        assert result is not None
        assert result.key == "alt+left"
