import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
    DATABASE_URL: str = "sqlite+aiosqlite:///./hr_pipeline.db"
    DEBUG: bool = True

settings = Settings()
