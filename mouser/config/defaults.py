"""生成默认配置"""

from mouser.config.schema import (
    ActionConfig,
    DirectionGesturesConfig,
    GestureConfig,
    ProfileConfig,
    ProfileInfo,
)


def create_default_profile() -> ProfileConfig:
    return ProfileConfig(
        profile=ProfileInfo(name="Default", description="默认配置"),
        buttons={
            "xbutton1": ActionConfig(action="key", key="alt+left"),
            "xbutton2": ActionConfig(action="key", key="alt+right"),
        },
        gestures=GestureConfig(
            activation_button="xbutton1",
            direction_threshold=50,
            directions=DirectionGesturesConfig(
                up=ActionConfig(action="key", key="ctrl+t"),
                down=ActionConfig(action="key", key="ctrl+w"),
                left=ActionConfig(action="key", key="alt+left"),
                right=ActionConfig(action="key", key="alt+right"),
            ),
        ),
    )
