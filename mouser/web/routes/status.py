"""实时状态 API"""

from fastapi import APIRouter, Request

router = APIRouter(tags=["status"])


@router.get("/status")
def get_status(request: Request):
    cm = request.app.state.config_manager
    engine = request.app.state.remap_engine
    profile = cm.active_profile

    return {
        "active_profile": profile.profile.name,
        "enabled": engine.enabled,
        "profile_count": len(cm.profiles),
        "button_mappings": len(profile.buttons),
        "gesture_enabled": profile.gestures.activation_button is not None,
    }


@router.post("/toggle")
def toggle_enabled(request: Request):
    engine = request.app.state.remap_engine
    gesture = request.app.state.gesture_detector
    engine.enabled = not engine.enabled
    gesture.enabled = engine.enabled
    return {"enabled": engine.enabled}
