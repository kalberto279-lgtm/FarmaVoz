"""Voz a texto: transcribe la grabación del micrófono (WAV) con SpeechRecognition.

Usa el reconocedor web gratuito de Google (requiere internet). Si no hay conexión o no se
entiende el audio, lanza un error claro y el usuario puede escribir la petición.
"""
import io

from app import config
from app.exceptions import FarmaVozError


class SpeechError(FarmaVozError):
    """No se pudo convertir el audio en texto."""


def transcribe(wav_bytes: bytes, language: str = config.SPEECH_LANGUAGE) -> str:
    import speech_recognition as sr

    if not wav_bytes:
        raise SpeechError("No se recibió audio. Pulsa el micrófono y habla.")
    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(io.BytesIO(wav_bytes)) as source:
            audio = recognizer.record(source)
        return recognizer.recognize_google(audio, language=language)
    except sr.UnknownValueError:
        raise SpeechError("No logré entender el audio. Intenta de nuevo, más cerca del micrófono.") from None
    except sr.RequestError:
        raise SpeechError("Sin conexión con el servicio de voz. Revisa tu internet o escribe la petición.") from None
    except ValueError:
        raise SpeechError("El formato de audio no es válido.") from None
