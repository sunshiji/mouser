"""配置数据模型（Pydantic）"""

from pydantic import BaseModel, Field


class ActionConfig(BaseModel):
    action: str = "key"
    key: str | None = None
    path: str | None = None
    template: list[list[float]] | None = None


class DirectionGesturesConfig(BaseModel):
    up: ActionConfig | None = None
    down: ActionConfig | None = None
    left: ActionConfig | None = None
    right: ActionConfig | None = None


class TrajectoryConfig(BaseModel):
    name: str
    action: ActionConfig
    template: list[list[float]] = Field(default_factory=list)


class GestureConfig(BaseModel):
    activation_button: str = "xbutton1"
    direction_threshold: int = 50
    directions: DirectionGesturesConfig = Field(default_factory=DirectionGesturesConfig)
    trajectories: list[TrajectoryConfig] = Field(default_factory=list)


class SensitivityConfig(BaseModel):
    enabled: bool = False
    multiplier: float = 1.0


class ScrollConfig(BaseModel):
    invert_vertical: bool = False
    invert_horizontal: bool = False
    speed_multiplier: float = 1.0


class AppMatchConfig(BaseModel):
    process: str | None = None
    window_title_contains: str | None = None


class ProfileInfo(BaseModel):
    name: str = "Default"
    description: str = ""


class ProfileConfig(BaseModel):
    profile: ProfileInfo = Field(default_factory=ProfileInfo)
    applications: list[AppMatchConfig] = Field(default_factory=list)
    buttons: dict[str, ActionConfig] = Field(default_factory=dict)
    gestures: GestureConfig = Field(default_factory=GestureConfig)
    sensitivity: SensitivityConfig = Field(default_factory=SensitivityConfig)
    scroll: ScrollConfig = Field(default_factory=ScrollConfig)
