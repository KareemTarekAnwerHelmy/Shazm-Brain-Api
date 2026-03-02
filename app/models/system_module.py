from sqlalchemy import Column, String, Integer
from app.db.base import Base

class SystemModule(Base):
    __tablename__ = "system_modules"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    status = Column(String)
    phase = Column(String)
    description = Column(String)
    progress = Column(Integer, default=0)
    icon = Column(String) # For storing lucide icon names if needed
