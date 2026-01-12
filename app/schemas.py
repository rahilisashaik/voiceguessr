from pydantic import BaseModel
from typing import Optional
from uuid import UUID
from datetime import datetime


class VoiceResponse(BaseModel):
    voice_key: UUID
    locale: str
    region: str
    client_id: str
    ref_clip_path: str
    quality_score: Optional[float]
    cartesia_voice_id: Optional[str]
    created_at: datetime
    cloned_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class CloneRequest(BaseModel):
    voice_key: UUID


class CloneResponse(BaseModel):
    cartesia_voice_id: str
    voice_key: UUID


class SynthesizeRequest(BaseModel):
    cartesia_voice_id: str
    text: str
    output_language: str = "en"


class LanguageInfo(BaseModel):
    code: str
    name: str
    regions: list[str]


class LanguagesResponse(BaseModel):
    languages: list[LanguageInfo]

