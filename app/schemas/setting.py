from pydantic import BaseModel
from typing import Optional, List

class SystemSettingBase(BaseModel):
    value: str
    description: Optional[str] = None

class SystemSettingCreate(SystemSettingBase):
    key: str

class SystemSettingUpdate(SystemSettingBase):
    pass

class SystemSettingInDBBase(SystemSettingBase):
    key: str

    class Config:
        from_attributes = True

class SystemSetting(SystemSettingInDBBase):
    pass

class SystemSettingBulkUpdate(BaseModel):
    settings: List[SystemSettingCreate]
