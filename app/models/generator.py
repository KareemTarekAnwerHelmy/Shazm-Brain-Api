from sqlalchemy import Column, String, Integer, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
import uuid

from app.db.base import Base

class GenerationJob(Base):
    __tablename__ = "generation_jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    status = Column(String, default="pending", index=True) # pending, processing, completed, failed
    total_prompts = Column(Integer, default=0)
    images_per_prompt = Column(Integer, default=1)
    aspect_ratio = Column(String, default="1:1")
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)

    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True)

    images = relationship("GeneratedImage", back_populates="job", cascade="all, delete-orphan")
    user = relationship("User", back_populates="generation_jobs")

class GeneratedImage(Base):
    __tablename__ = "generated_images"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    job_id = Column(UUID(as_uuid=True), ForeignKey("generation_jobs.id", ondelete="CASCADE"))
    prompt = Column(String, nullable=False)
    image_url = Column(String, nullable=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    job = relationship("GenerationJob", back_populates="images")
