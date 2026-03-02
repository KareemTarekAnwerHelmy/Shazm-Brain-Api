from pydantic import BaseModel, UUID4, HttpUrl
from typing import Optional, List
from datetime import datetime

# Shared properties
class GeneratedImageBase(BaseModel):
    prompt: str
    image_url: str

class GeneratedImageCreate(GeneratedImageBase):
    pass

class GeneratedImage(GeneratedImageBase):
    id: UUID4
    job_id: UUID4
    created_at: datetime

    class Config:
        from_attributes = True

class GenerationJobBase(BaseModel):
    status: str = "pending"
    total_prompts: int = 0
    images_per_prompt: int = 1
    aspect_ratio: str = "1:1"

# Properties to receive on job creation
class StartJobRequest(BaseModel):
    prompts: List[str]
    images_per_prompt: int = 1
    aspect_ratio: str = "1:1"

class GenerationJobCreate(GenerationJobBase):
    pass

# Properties to return to client
class GenerationJob(GenerationJobBase):
    id: UUID4
    created_at: datetime
    completed_at: Optional[datetime] = None
    images: List[GeneratedImage] = []

    class Config:
        from_attributes = True

# n8n Webhook incoming payload payload
class WebhookImagePayload(BaseModel):
    prompt: str
    url: str

class WebhookRequest(BaseModel):
    success: bool
    images: List[WebhookImagePayload] = []
    error: Optional[str] = None
