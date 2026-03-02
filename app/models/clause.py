from sqlalchemy import Column, String, Integer, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID

from app.db.base import Base

class Clause(Base):
    __tablename__ = "clauses"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    clause_type = Column(String, nullable=False, index=True) # e.g., Liability, Termination, Payment
    count = Column(Integer, nullable=False, default=0)

    document = relationship("Document", back_populates="clauses")
