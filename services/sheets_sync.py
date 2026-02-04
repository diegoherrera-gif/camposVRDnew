import gspread
from oauth2client.service_account import ServiceAccountCredentials
import os
import json

# Alcances requeridos por Google Sheets API
SCOPE = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive"
]

class SheetsService:
    def __init__(self, credentials_path: str = "credentials.json", sheet_name: str = "VRD_Data_Mirror"):
        self.client = None
        self.sheet = None
        self.credentials_path = credentials_path
        self.sheet_name = sheet_name

    def connect(self):
        """Conecta a la API de Google Sheets."""
        if not os.path.exists(self.credentials_path):
            print(f"Advertencia: No se encontró el archivo de credenciales {self.credentials_path}")
            return False

        try:
            creds = ServiceAccountCredentials.from_json_keyfile_name(self.credentials_path, SCOPE)
            self.client = gspread.authorize(creds)
            # Intenta abrir la hoja, si no existe, la crea (si tiene permisos)
            try:
                self.sheet = self.client.open(self.sheet_name).sheet1
            except gspread.SpreadsheetNotFound:
                print(f"Hoja '{self.sheet_name}' no encontrada. Intentando crearla...")
                sh = self.client.create(self.sheet_name)
                sh.share('tu_email@gmail.com', perm_type='user', role='writer') # Reemplazar con email real
                self.sheet = sh.sheet1
            
            print("Conectado exitosamente a Google Sheets.")
            return True
        except Exception as e:
            print(f"Error al conectar con Google Sheets: {e}")
            return False

    def sync_row(self, data_dict: dict):
        """Agrega una fila de datos a la hoja de cálculo."""
        if not self.sheet:
            if not self.connect():
                return False
        
        try:
            # Obtener encabezados actuales
            headers = self.sheet.row_values(1)
            
            # Si está vacía, crear encabezados basados en las llaves del dict
            if not headers:
                headers = list(data_dict.keys())
                self.sheet.append_row(headers)
            
            # Mapear valores a las columnas correctas
            row_values = []
            for header in headers:
                row_values.append(data_dict.get(header, ""))
            
            # Agregar nuevos encabezados si hay llaves nuevas (Lógica básica, puede mejorarse)
            # Por simplicidad, aquí solo agregamos la fila mapeada
            
            self.sheet.append_row(row_values)
            return True
        except Exception as e:
            print(f"Error al sincronizar fila: {e}")
            return False
