from .client import Client, ClientCreate, ClientUpdate, Report, ReportCreate
from pydantic import BaseModel
from .generator import (
    GenerationJob, 
    GenerationJobCreate, 
    StartJobRequest, 
    GeneratedImage, 
    GeneratedImageCreate, 
    WebhookRequest
)

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenPayload(BaseModel):
    sub: str = None
