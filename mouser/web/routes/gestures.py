"""手势配置 API"""

from fastapi import APIRouter, Request
from pydantic import BaseModel

router = APIRouter(tags=["gestures"])


class TrajectoryRecordRequest(BaseModel):
    name: str
    points: list[list[float]]


@router.get("/gestures/config")
def get_gesture_config(request: Request):
    cm = request.app.state.config_manager
    profile = cm.active_profile
    return profile.gestures.model_dump()


@router.post("/gestures/test")
def test_trajectory(body: TrajectoryRecordRequest, request: Request):
    """测试一个手绘轨迹是否匹配已有模板"""
    detector = request.app.state.gesture_detector
    points = [(p[0], p[1]) for p in body.points]
    from mouser.gesture.trajectory import TrajectoryRecognizer

    recognizer = detector._trajectory
    name, score = recognizer.recognize(points)
    return {"matched": name, "score": round(score, 3)}


@router.post("/gestures/record")
def record_trajectory(body: TrajectoryRecordRequest, request: Request):
    """录制一个新的轨迹模板并保存到当前配置"""
    cm = request.app.state.config_manager
    profile = cm.active_profile
    points = body.points

    from mouser.config.schema import ActionConfig, TrajectoryConfig
    traj = TrajectoryConfig(
        name=body.name,
        action=ActionConfig(action="key", key=""),
        template=points,
    )
    profile.gestures.trajectories.append(traj)
    cm.save_profile(profile)

    # 重新配置手势检测器
    detector = request.app.state.gesture_detector
    detector.configure(profile.gestures)

    return {"message": f"轨迹 '{body.name}' 已录制", "point_count": len(points)}
