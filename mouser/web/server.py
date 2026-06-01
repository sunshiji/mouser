"""FastAPI Web 服务器"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from mouser.config.manager import ConfigManager
from mouser.gesture.detector import GestureDetector
from mouser.remap.engine import RemapEngine


def create_app(
    config_manager: ConfigManager,
    remap_engine: RemapEngine,
    gesture_detector: GestureDetector,
) -> FastAPI:
    app = FastAPI(title="Mouser", version="0.1.0")

    app.state.config_manager = config_manager
    app.state.remap_engine = remap_engine
    app.state.gesture_detector = gesture_detector

    from mouser.web.routes.profiles import router as profiles_router
    from mouser.web.routes.devices import router as devices_router
    from mouser.web.routes.gestures import router as gestures_router
    from mouser.web.routes.status import router as status_router

    app.include_router(profiles_router, prefix="/api")
    app.include_router(devices_router, prefix="/api")
    app.include_router(gestures_router, prefix="/api")
    app.include_router(status_router, prefix="/api")

    static_dir = Path(__file__).parent / "static"
    app.mount("/", StaticFiles(directory=str(static_dir), html=True), name="static")

    return app
