import os
import requests
import io
# Asumiendo que se usará la librería de OpenAI para Whisper
import openai

class VoiceService:
    def __init__(self):
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.elevenlabs_api_key = os.getenv("ELEVENLABS_API_KEY")
        self.voice_id = "21m00Tcm4TlvDq8ikWAM" # ID de voz por defecto (Rachel), cambiar a gusto

    def speech_to_text(self, audio_file_path: str) -> str:
        """Convierte audio a texto usando Whisper."""
        if not self.openai_api_key:
            print("Error: OPENAI_API_KEY no configurada.")
            return ""

        try:
            with open(audio_file_path, "rb") as audio_file:
                transcript = openai.Audio.transcribe(
                    model="whisper-1", 
                    file=audio_file,
                    api_key=self.openai_api_key
                )
            return transcript["text"]
        except Exception as e:
            print(f"Error en STT: {e}")
            return ""

    def text_to_speech(self, text: str, output_path: str = "output_audio.mp3") -> str:
        """Convierte texto a audio usando ElevenLabs."""
        if not self.elevenlabs_api_key:
            print("Error: ELEVENLABS_API_KEY no configurada.")
            return ""

        url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}"
        headers = {
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
            "xi-api-key": self.elevenlabs_api_key
        }
        data = {
            "text": text,
            "model_id": "eleven_monolingual_v1",
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.5
            }
        }

        try:
            response = requests.post(url, json=data, headers=headers)
            if response.status_code == 200:
                with open(output_path, "wb") as f:
                    f.write(response.content)
                return output_path
            else:
                print(f"Error en TTS: {response.status_code} - {response.text}")
                return ""
        except Exception as e:
            print(f"Excepción en TTS: {e}")
            return ""
