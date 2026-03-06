from sqlalchemy import Column, String, Integer, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
import uuid

from app.db.base import Base

class Document(Base):
    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id", ondelete="SET NULL"), nullable=True, index=True)
    
    name = Column(String, nullable=False, index=True)
    type = Column(String, nullable=False) # e.g., PDF, DOCX
    status = Column(String, nullable=False, default="Processing") # e.g., Processing, Analyzed, Action Required
    risk_level = Column(String, nullable=False, default="Pending") # e.g., Low, High, Pending
    nodes_count = Column(Integer, nullable=False, default=0)
    
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())
    analyzed_at = Column(DateTime(timezone=True), nullable=True)
 
    owner = relationship("User", back_populates="documents")
    client = relationship("Client", back_populates="documents")
    risk_scores = relationship("RiskScore", back_populates="document", cascade="all, delete-orphan")
    clauses = relationship("Clause", back_populates="document", cascade="all, delete-orphan")
