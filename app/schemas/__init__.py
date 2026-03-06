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
from . import setting
from .user import User, UserCreate, UserUpdate

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenPayload(BaseModel):
    sub: str = None
