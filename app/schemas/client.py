from pydantic import BaseModel, UUID4, EmailStr
from typing import Optional, List
from datetime import datetime

class ReportBase(BaseModel):
    title: str
    module: str
    size_mb: float
    file_type: str

class ReportCreate(ReportBase):
    pass

class Report(ReportBase):
    id: UUID4
    client_id: UUID4
    created_at: datetime

    class Config:
        orm_mode = True

class ClientBase(BaseModel):
    name: str
    industry: str
    status: str
    mrr: float
    contact_email: Optional[str] = None
    projects_active: int = 0

class ClientCreate(ClientBase):
    pass

class ClientUpdate(BaseModel):
    name: Optional[str] = None
    industry: Optional[str] = None
    status: Optional[str] = None
    mrr: Optional[float] = None
    contact_email: Optional[str] = None
    projects_active: Optional[int] = None

class Client(ClientBase):
    id: UUID4
    last_active_at: Optional[datetime]
    created_at: datetime
    reports: List[Report] = []

    class Config:
        orm_mode = True
