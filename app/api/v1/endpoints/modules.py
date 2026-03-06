from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models
from app.api import deps
from app.schemas.system_module import SystemModuleSchema

router = APIRouter()

@router.get("/", response_model=List[SystemModuleSchema])
def get_modules(
    db: Session = Depends(deps.get_db),
    current_user: models.User = Depends(deps.get_current_active_user),
) -> List[SystemModuleSchema]:
    """
    Retrieve all system modules and their status
    """
    return db.query(models.SystemModule).all()

@router.get("/{module_name}", response_model=SystemModuleSchema)
def get_module_by_name(
    module_name: str,
    db: Session = Depends(deps.get_db),
    current_user: models.User = Depends(deps.get_current_active_user),
) -> SystemModuleSchema:
    """
    Get status for a specific module
    """
    module = db.query(models.SystemModule).filter(models.SystemModule.name == module_name).first()
    if not module:
        raise HTTPException(status_code=404, detail="Module not found")
    return module
