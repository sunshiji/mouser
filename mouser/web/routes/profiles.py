"""配置文件 CRUD API"""

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from mouser.config.schema import ProfileConfig

router = APIRouter(tags=["profiles"])


class ProfileCreateRequest(BaseModel):
    name: str
    description: str = ""


@router.get("/profiles")
def list_profiles(request: Request):
    cm = request.app.state.config_manager
    profiles = []
    active = cm.active_profile
    for name, p in cm.profiles.items():
        profiles.append({
            "name": name,
            "description": p.profile.description,
            "active": name == active.profile.name,
            "app_count": len(p.applications),
            "button_count": len(p.buttons),
        })
    return {"profiles": profiles}


@router.get("/profiles/{name}")
def get_profile(name: str, request: Request):
    cm = request.app.state.config_manager
    profiles = cm.profiles
    if name not in profiles:
        raise HTTPException(status_code=404, detail="配置不存在")
    return profiles[name].model_dump(exclude_none=True)


@router.post("/profiles")
def create_profile(body: ProfileCreateRequest, request: Request):
    cm = request.app.state.config_manager
    if body.name in cm.profiles:
        raise HTTPException(status_code=409, detail="配置名称已存在")

    from mouser.config.defaults import create_default_profile
    profile = create_default_profile()
    profile.profile.name = body.name
    profile.profile.description = body.description
    cm.save_profile(profile)
    return {"message": "创建成功", "name": body.name}


@router.put("/profiles/{name}")
def update_profile(name: str, body: dict, request: Request):
    cm = request.app.state.config_manager
    if name not in cm.profiles:
        raise HTTPException(status_code=404, detail="配置不存在")

    try:
        profile = ProfileConfig(**body)
        profile.profile.name = name
        cm.save_profile(profile)
        # 如果是当前活动配置，重新应用
        if cm.active_profile.profile.name == name:
            cm.activate(name)
        return {"message": "更新成功"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/profiles/{name}")
def delete_profile(name: str, request: Request):
    cm = request.app.state.config_manager
    if not cm.delete_profile(name):
        raise HTTPException(status_code=400, detail="无法删除（默认配置不可删除）")
    return {"message": "删除成功"}


@router.post("/profiles/{name}/activate")
def activate_profile(name: str, request: Request):
    cm = request.app.state.config_manager
    if not cm.activate(name):
        raise HTTPException(status_code=404, detail="配置不存在")
    return {"message": f"已切换到 {name}"}
