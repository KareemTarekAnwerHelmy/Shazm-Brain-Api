from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "Shazm Brain API"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "a_very_secret_key_change_in_production_12345" # Should be long and random
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7 # 7 days
    
    # CORS
    BACKEND_CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173", "http://168.231.109.195", "http://168.231.109.195:9000"]

    # Postgres Connection Settings
    DATABASE_URL: str

    # n8n Webhook
    N8N_WEBHOOK_URL: str

    # Gemini API
    GEMINI_API_KEY: str

    model_config = {
        "env_file": ".env",
        "case_sensitive": True
    }


settings = Settings()
