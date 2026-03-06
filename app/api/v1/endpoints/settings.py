from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app import models, schemas
from app.api import deps

router = APIRouter()

@router.get("/", response_model=List[schemas.setting.SystemSetting])
def read_settings(
    db: Session = Depends(deps.get_db),
    current_user: models.User = Depends(deps.get_current_active_user),
    skip: int = 0,
    limit: int = 100,
) -> Any:
    """
    Retrieve all system settings.
    """
    settings = db.query(models.system_setting.SystemSetting).offset(skip).limit(limit).all()
    return settings

@router.get("/{key}", response_model=schemas.setting.SystemSetting)
def read_setting_by_key(
    key: str,
    db: Session = Depends(deps.get_db),
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Get a specific setting by key.
    """
    setting = db.query(models.system_setting.SystemSetting).filter(models.system_setting.SystemSetting.key == key).first()
    if not setting:
        raise HTTPException(status_code=404, detail="Setting not found")
    return setting

@router.post("/", response_model=schemas.setting.SystemSetting)
def upsert_setting(
    *,
    db: Session = Depends(deps.get_db),
    setting_in: schemas.setting.SystemSettingCreate,
    current_user: models.User = Depends(deps.get_current_admin_user),
) -> Any:
    """
    Create or update a system setting.
    """
    setting = db.query(models.system_setting.SystemSetting).filter(models.system_setting.SystemSetting.key == setting_in.key).first()
    if setting:
        setting.value = setting_in.value
        if setting_in.description is not None:
            setting.description = setting_in.description
    else:
        setting = models.system_setting.SystemSetting(
            key=setting_in.key,
            value=setting_in.value,
            description=setting_in.description
        )
        db.add(setting)
        
    db.commit()
    db.refresh(setting)
    return setting

@router.post("/bulk", response_model=List[schemas.setting.SystemSetting])
def bulk_upsert_settings(
    *,
    db: Session = Depends(deps.get_db),
    settings_in: schemas.setting.SystemSettingBulkUpdate,
    current_user: models.User = Depends(deps.get_current_admin_user),
) -> Any:
    """
    Create or update multiple system settings at once.
    """
    results = []
    for item in settings_in.settings:
        setting = db.query(models.system_setting.SystemSetting).filter(models.system_setting.SystemSetting.key == item.key).first()
        if setting:
            setting.value = item.value
            if item.description is not None:
                setting.description = item.description
        else:
            setting = models.system_setting.SystemSetting(
                key=item.key,
                value=item.value,
                description=item.description
            )
            db.add(setting)
        results.append(setting)
        
    db.commit()
    for setting in results:
        db.refresh(setting)
        
    return results
