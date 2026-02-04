from .sheets_sync import SheetsService

# Extendemos/Modificamos la clase para la logica especifica de VRD
class VRDSheetsService(SheetsService):
    def sync_vrd_record(self, user_data: dict, survey_data: dict, results_data: dict):
        """
        Sincroniza un registro completo (User + Survey + Results) 
        en una sola fila plana.
        """
        if not self.sheet:
            if not self.connect():
                return False

        # 1. Aplanar todo en un solo diccionario ordenado
        # Esta logica es critica para mantener el orden A-BD
        
        # Combinar todo
        full_record = {}
        
        # --- BLOQUE A: ZOHO (A-Z aprox) ---
        full_record.update(user_data) # Asumimos que user_data ya trae las claves correctas
        
        # --- BLOQUE B: VRD (AA-AZ aprox) ---
        full_record.update(survey_data)
        
        # --- BLOQUE C: RESULTADOS (BA-BD) ---
        full_record.update(results_data)

        # Enviar a hoja
        return self.sync_row(full_record)
