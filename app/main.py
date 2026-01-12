from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.responses import Response, StreamingResponse
from sqlalchemy.orm import Session
from typing import Optional
from app.database import get_db
from app.services.voice_service import VoiceService
from app.schemas import (
    VoiceResponse,
    CloneRequest,
    CloneResponse,
    SynthesizeRequest,
    LanguagesResponse,
    LanguageInfo,
)

app = FastAPI(title="VoiceGuessr API", version="1.0.0")


# Language/region mapping
LANGUAGES = {
    "en": {"name": "English", "regions": ["us", "uk", "au", "ca"]},
    "es": {"name": "Spanish", "regions": ["mx", "es", "ar", "co"]},
    "fr": {"name": "French", "regions": ["fr", "ca"]},
    "hi": {"name": "Hindi", "regions": ["in"]},
    "de": {"name": "German", "regions": ["de", "at"]},
    "it": {"name": "Italian", "regions": ["it"]},
    "pt": {"name": "Portuguese", "regions": ["br", "pt"]},
    "ja": {"name": "Japanese", "regions": ["jp"]},
    "zh": {"name": "Chinese", "regions": ["cn", "tw"]},
    "ko": {"name": "Korean", "regions": ["kr"]},
}


@app.get("/languages", response_model=LanguagesResponse)
async def get_languages():
    """Get supported languages and regions."""
    languages = [
        LanguageInfo(code=code, name=info["name"], regions=info["regions"])
        for code, info in LANGUAGES.items()
    ]
    return LanguagesResponse(languages=languages)


@app.get("/voices", response_model=list[VoiceResponse])
async def get_voices(
    language: Optional[str] = Query(None, description="Language code (e.g., 'en', 'es')"),
    region: Optional[str] = Query(None, description="Region code (e.g., 'us', 'mx')"),
    db: Session = Depends(get_db),
):
    """Get available voices filtered by language and/or region."""
    voice_service = VoiceService(db)
    voices = voice_service.get_voices(language=language, region=region)
    return voices


@app.post("/clone", response_model=CloneResponse)
async def clone_voice(
    request: CloneRequest,
    db: Session = Depends(get_db),
):
    """
    Clone a voice in Cartesia.
    If already cloned, returns existing cartesia_voice_id.
    """
    voice_service = VoiceService(db)
    try:
        cartesia_voice_id = await voice_service.clone_voice(request.voice_key)
        return CloneResponse(
            cartesia_voice_id=cartesia_voice_id,
            voice_key=request.voice_key,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to clone voice: {str(e)}")


@app.post("/synthesize")
async def synthesize(
    request: SynthesizeRequest,
    db: Session = Depends(get_db),
):
    """
    Generate speech using a cloned voice.
    Returns audio file (PCM16 format).
    """
    voice_service = VoiceService(db)
    try:
        audio_bytes = await voice_service.synthesize(
            cartesia_voice_id=request.cartesia_voice_id,
            text=request.text,
            output_language=request.output_language,
        )
        return Response(
            content=audio_bytes,
            media_type="audio/wav",
            headers={
                "Content-Disposition": "attachment; filename=synthesized.wav"
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to synthesize: {str(e)}")


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok"}

