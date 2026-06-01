"""$1 Unistroke Recognizer - 轨迹手势识别

算法步骤:
1. 重采样为 N 个等距点
2. 旋转使起始角度归零
3. 缩放到标准边界框
4. 平移质心到原点
5. 与模板比较欧氏距离
"""

import math

from mouser.utils.constants import (
    TRAJECTORY_MATCH_THRESHOLD,
    TRAJECTORY_NUM_POINTS,
    TRAJECTORY_SQUARE_SIZE,
)

Point = tuple[float, float]


def _distance(p1: Point, p2: Point) -> float:
    return math.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2)


def _path_length(points: list[Point]) -> float:
    total = 0.0
    for i in range(1, len(points)):
        total += _distance(points[i - 1], points[i])
    return total


def _centroid(points: list[Point]) -> Point:
    cx = sum(p[0] for p in points) / len(points)
    cy = sum(p[1] for p in points) / len(points)
    return (cx, cy)


def _resample(points: list[Point], n: int) -> list[Point]:
    total_length = _path_length(points)
    if total_length == 0:
        return [points[0]] * n

    interval = total_length / (n - 1)
    new_points = [points[0]]
    accumulated = 0.0
    i = 1

    while i < len(points) and len(new_points) < n:
        d = _distance(points[i - 1], points[i])
        if accumulated + d >= interval:
            ratio = (interval - accumulated) / d
            nx = points[i - 1][0] + ratio * (points[i][0] - points[i - 1][0])
            ny = points[i - 1][1] + ratio * (points[i][1] - points[i - 1][1])
            new_points.append((nx, ny))
            points = [((nx, ny))] + points[i:]
            i = 1
            accumulated = 0.0
        else:
            accumulated += d
            i += 1

    while len(new_points) < n:
        new_points.append(points[-1])

    return new_points[:n]


def _rotate_to_zero(points: list[Point]) -> list[Point]:
    c = _centroid(points)
    angle = math.atan2(c[1] - points[0][1], c[0] - points[0][0])
    return _rotate_by(points, -angle)


def _rotate_by(points: list[Point], angle: float) -> list[Point]:
    c = _centroid(points)
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    result = []
    for p in points:
        dx = p[0] - c[0]
        dy = p[1] - c[1]
        result.append((dx * cos_a - dy * sin_a + c[0], dx * sin_a + dy * cos_a + c[1]))
    return result


def _scale_to_square(points: list[Point], size: float) -> list[Point]:
    min_x = min(p[0] for p in points)
    max_x = max(p[0] for p in points)
    min_y = min(p[1] for p in points)
    max_y = max(p[1] for p in points)

    width = max_x - min_x
    height = max_y - min_y

    if width == 0:
        width = 1.0
    if height == 0:
        height = 1.0

    return [(p[0] * size / width, p[1] * size / height) for p in points]


def _translate_to_origin(points: list[Point]) -> list[Point]:
    c = _centroid(points)
    return [(p[0] - c[0], p[1] - c[1]) for p in points]


def _path_distance_at(points_a: list[Point], points_b: list[Point]) -> float:
    total = 0.0
    for i in range(len(points_a)):
        total += _distance(points_a[i], points_b[i])
    return total / len(points_a)


class TrajectoryTemplate:
    def __init__(self, name: str, points: list[Point]):
        self.name = name
        self.points = self._preprocess(points)

    def _preprocess(self, points: list[Point]) -> list[Point]:
        points = _resample(points, TRAJECTORY_NUM_POINTS)
        points = _rotate_to_zero(points)
        points = _scale_to_square(points, TRAJECTORY_SQUARE_SIZE)
        points = _translate_to_origin(points)
        return points


class TrajectoryRecognizer:
    def __init__(self):
        self.templates: list[TrajectoryTemplate] = []

    def add_template(self, name: str, points: list[Point]):
        self.templates.append(TrajectoryTemplate(name, points))

    def clear_templates(self):
        self.templates.clear()

    def recognize(self, points: list[Point]) -> tuple[str | None, float]:
        """识别轨迹，返回 (模板名称, 置信度) 或 (None, 0)"""
        if len(points) < 5:
            return None, 0.0

        processed = _resample(points, TRAJECTORY_NUM_POINTS)
        processed = _rotate_to_zero(processed)
        processed = _scale_to_square(processed, TRAJECTORY_SQUARE_SIZE)
        processed = _translate_to_origin(processed)

        best_name = None
        best_distance = float("inf")

        for template in self.templates:
            d = _path_distance_at(processed, template.points)
            if d < best_distance:
                best_distance = d
                best_name = template.name

        half_diagonal = 0.5 * math.sqrt(TRAJECTORY_SQUARE_SIZE**2 + TRAJECTORY_SQUARE_SIZE**2)
        score = 1.0 - best_distance / half_diagonal

        if score >= TRAJECTORY_MATCH_THRESHOLD:
            return best_name, score
        return None, score
