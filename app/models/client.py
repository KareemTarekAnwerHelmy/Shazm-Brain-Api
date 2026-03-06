from sqlalchemy import Column, String, Float, Integer, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
import uuid

from app.db.base import Base

class Client(Base):
    __tablename__ = "clients"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    name = Column(String, nullable=False, index=True)
    industry = Column(String, nullable=False)
    status = Column(String, nullable=False, default="Onboarding")  # Active, Onboarding, Inactive
    mrr = Column(Float, nullable=False, default=0.0)
    contact_email = Column(String, nullable=True)
    projects_active = Column(Integer, nullable=False, default=0)
    
    last_active_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
 
    reports = relationship("Report", back_populates="client", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="client", cascade="all, delete-orphan")
