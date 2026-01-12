from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import List, Optional
from uuid import UUID
from datetime import datetime
from app.models import Voice
from app.services.cartesia import get_cartesia_client
from app.config import settings
import os


class VoiceService:
    def __init__(self, db: Session):
        self.db = db
        self.cartesia_client = get_cartesia_client()
    
    def get_voices(
        self,
        language: Optional[str] = None,
        region: Optional[str] = None
    ) -> List[Voice]:
        """Get voices filtered by language and/or region."""
        query = self.db.query(Voice)
        
        if language:
            query = query.filter(Voice.locale == language)
        if region:
            query = query.filter(Voice.region == region)
        
        return query.all()
    
    def get_voice_by_key(self, voice_key: UUID) -> Optional[Voice]:
        """Get a voice by its key."""
        return self.db.query(Voice).filter(Voice.voice_key == voice_key).first()
    
    async def clone_voice(self, voice_key: UUID) -> str:
        """
        Clone a voice in Cartesia if not already cloned.
        Returns the cartesia_voice_id.
        """
        voice = self.get_voice_by_key(voice_key)
        if not voice:
            raise ValueError(f"Voice {voice_key} not found")
        
        # If already cloned, return existing ID
        if voice.cartesia_voice_id:
            return voice.cartesia_voice_id
        
        # Clone in Cartesia
        ref_clip_path = voice.ref_clip_path
        if not os.path.isabs(ref_clip_path):
            ref_clip_path = os.path.join(settings.ref_clips_path, ref_clip_path)
        
        if not os.path.exists(ref_clip_path):
            raise FileNotFoundError(f"Reference clip not found: {ref_clip_path}")
        
        cartesia_voice_id = await self.cartesia_client.clone_voice(ref_clip_path)
        
        # Update voice record
        voice.cartesia_voice_id = cartesia_voice_id
        voice.cloned_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(voice)
        
        return cartesia_voice_id
    
    async def synthesize(
        self,
        cartesia_voice_id: str,
        text: str,
        output_language: str
    ) -> bytes:
        """Generate speech using a cloned voice."""
        return await self.cartesia_client.synthesize(
            text=text,
            voice_id=cartesia_voice_id,
            output_language=output_language
        )

