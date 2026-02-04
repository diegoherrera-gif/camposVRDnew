from services.voice_service import VoiceService
from services.zoho_crm import ZohoCRMClient
from services.sheets_sync import SheetsService

class BotLogic:
    def __init__(self, voice_service: VoiceService, crm_client: ZohoCRMClient, sheets_service: SheetsService):
        self.voice = voice_service
        self.crm = crm_client
        self.sheets = sheets_service

    def process_audio_input(self, audio_path: str, user_id: str = None):
        """Procesa una entrada de audio completa (STT -> Lógica -> TTS)."""
        
        # 1. Speech to Text
        user_text = self.voice.speech_to_text(audio_path)
        print(f"Usuario dijo: {user_text}")

        # 2. Lógica de Conversación (Simplificada para demostración)
        response_text = self.determine_response(user_text, user_id)

        # 3. Text to Speech
        audio_output = self.voice.text_to_speech(response_text)
        
        # 4. Registrar Interacción (Opcional, agregar lógica de BD aquí)
        
        return audio_output, response_text

    def determine_response(self, text: str, user_id: str) -> str:
        """Determina qué responder basado en el input."""
        # TODO: Implementar lógica real, posiblemente usando un LLM (OpenAI GPT)
        
        # Ejemplo muy básico de palabras clave
        text_lower = text.lower()
        if "precio" in text_lower:
            return "Nuestros precios comienzan desde $100 dólares mensuales."
        elif "horario" in text_lower:
            return "Atendemos de lunes a viernes de 9 a 6 de la tarde."
        elif "agendar" in text_lower:
            return "Claro, ¿qué día te gustaría agendar?"
        else:
            return "Entendido, cuéntame más sobre eso."
