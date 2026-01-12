from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Database
    database_url: str
    
    # Cartesia API (for voice cloning and TTS)
    cartesia_api_key: str
    
    # Common Voice / Mozilla Dataset (if using API access)
    mozilla_api_key: Optional[str] = None
    mozilla_client_id: Optional[str] = None
    
    # Application
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    audio_storage_path: str = "./storage/audio"
    ref_clips_path: str = "./storage/ref_clips"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()

