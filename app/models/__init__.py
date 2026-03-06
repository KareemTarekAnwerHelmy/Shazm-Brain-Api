# Import all models here so that Alembic's env.py can automatically discover them via Base.metadata
from .user import User
from .document import Document
from .risk_score import RiskScore
from .clause import Clause
from .client import Client
from .report import Report
from .system_module import SystemModule
from .generator import GenerationJob, GeneratedImage
from .system_setting import SystemSetting
