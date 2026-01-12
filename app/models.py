from sqlalchemy import Column, String, Float, DateTime, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
import uuid
from app.database import Base


class Voice(Base):
    __tablename__ = "voices"

    voice_key = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    locale = Column(String(10), nullable=False, index=True)
    region = Column(String(50), nullable=False, index=True)
    client_id = Column(String(255), nullable=False)  # Common Voice speaker id
    ref_clip_path = Column(Text, nullable=False)
    quality_score = Column(Float, nullable=True)
    cartesia_voice_id = Column(String(255), nullable=True, unique=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    cloned_at = Column(DateTime(timezone=True), nullable=True)

