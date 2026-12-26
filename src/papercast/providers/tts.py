import httpx
from openai import OpenAI

from papercast.config import Settings


class TtsProviderError(RuntimeError):
    pass


def _voice_for(settings: Settings, speaker: str) -> str:
    if settings.tts_provider == "openai":
        return settings.openai_tts_narrator_voice or "alloy"
    voices = {
        "researcher": settings.elevenlabs_panel_researcher_voice_id,
        "engineer": settings.elevenlabs_panel_engineer_voice_id,
        "product_manager": settings.elevenlabs_panel_product_manager_voice_id,
        "skeptic": settings.elevenlabs_panel_skeptic_voice_id,
    }
    return voices.get(speaker) or settings.elevenlabs_narrator_voice_id or ""


def synthesize_mp3(*, settings: Settings, text: str, speaker: str) -> bytes:
    voice = _voice_for(settings, speaker)
    try:
        if settings.tts_provider == "openai":
            if not settings.openai_api_key:
                raise TtsProviderError("PAPERCAST_OPENAI_API_KEY is required for OpenAI TTS")
            response = OpenAI(api_key=settings.openai_api_key, timeout=120).audio.speech.create(
                model=settings.openai_tts_model, voice=voice, input=text, response_format="mp3"
            )
            audio = response.read()
        elif settings.tts_provider == "elevenlabs":
            if not settings.elevenlabs_api_key or not voice:
                raise TtsProviderError("ElevenLabs API key and narrator voice are required")
            response = httpx.post(
                f"https://api.elevenlabs.io/v1/text-to-speech/{voice}",
                headers={"xi-api-key": settings.elevenlabs_api_key, "accept": "audio/mpeg"},
                json={
                    "text": text,
                    "model_id": settings.elevenlabs_model,
                    "output_format": "mp3_44100_128",
                },
                timeout=120,
            )
            response.raise_for_status()
            audio = response.content
        else:
            raise TtsProviderError(f"unsupported TTS provider: {settings.tts_provider}")
    except TtsProviderError:
        raise
    except Exception as exc:
        raise TtsProviderError("speech synthesis failed") from exc
    if not audio.startswith(b"ID3") and not audio.startswith(b"\xff\xfb"):
        raise TtsProviderError("TTS provider did not return MP3 audio")
    return audio
