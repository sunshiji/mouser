"""设备检测 API"""

from fastapi import APIRouter

from mouser.hooks.device_detect import detect_logitech_mice

router = APIRouter(tags=["devices"])


@router.get("/devices")
def list_devices():
    mice = detect_logitech_mice()
    return {"devices": mice, "count": len(mice)}
