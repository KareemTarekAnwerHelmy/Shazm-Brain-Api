from sqlalchemy import Column, String, Integer, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID

from app.db.base import Base

class RiskScore(Base):
    __tablename__ = "risk_scores"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    category = Column(String, nullable=False, index=True) # e.g., Financial, Operational, Compliance
    score = Column(Integer, nullable=False, default=0) # 0-100

    document = relationship("Document", back_populates="risk_scores")
