import httpx
from typing import Optional
from pathlib import Path
from app.config import settings


class CartesiaClient:
    """
    Client for Cartesia API.
    Note: API endpoints and request formats may need adjustment based on
    actual Cartesia API documentation.
    """
    BASE_URL = "https://api.cartesia.ai"
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.headers = {
            "x-api-key": api_key,
        }
    
    async def clone_voice(self, audio_file_path: str) -> str:
        """
        Clone a voice from a reference audio file.
        Returns the cartesia_voice_id.
        
        Note: This is a placeholder implementation. Adjust based on actual
        Cartesia API documentation for voice cloning.
        """
        url = f"{self.BASE_URL}/v1/voices/clone"
        
        with open(audio_file_path, "rb") as audio_file:
            files = {"audio": (Path(audio_file_path).name, audio_file, "audio/wav")}
            data = {}
            
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    url,
                    headers=self.headers,
                    files=files,
                    data=data
                )
                response.raise_for_status()
                result = response.json()
                # Adjust based on actual API response structure
                return result.get("id") or result.get("voice_id") or result.get("cartesia_voice_id")
    
    async def synthesize(
        self,
        text: str,
        voice_id: str,
        output_language: str = "en",
        model: str = "sonic"
    ) -> bytes:
        """
        Generate speech using a cloned voice.
        Returns audio bytes.
        
        Note: This is a placeholder implementation. Adjust based on actual
        Cartesia API documentation for TTS.
        """
        url = f"{self.BASE_URL}/v1/audio/speech"
        
        payload = {
            "text": text,
            "voice_id": voice_id,
            "model": model,
            "language": output_language,
            "output_format": "pcm16",
            "sample_rate": 22050,
        }
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                url,
                headers=self.headers,
                json=payload
            )
            response.raise_for_status()
            return response.content


# Global client instance
cartesia_client: Optional[CartesiaClient] = None


def get_cartesia_client() -> CartesiaClient:
    global cartesia_client
    if cartesia_client is None:
        cartesia_client = CartesiaClient(settings.cartesia_api_key)
    return cartesia_client

