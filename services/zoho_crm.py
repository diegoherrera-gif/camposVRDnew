import requests
from .zoho_oauth import ZohoOAuthService

class ZohoCRMClient:
    def __init__(self, oauth_service: ZohoOAuthService):
        self.oauth = oauth_service
        self.base_url = "https://www.zohoapis.com/crm/v2" 

    def search_contact_by_doc(self, doc_number: str):
        """
        Busca contacto por número de documento y retorna dict normalizado con los 26 campos.
        """
        token = self.oauth.get_valid_token()
        if not token:
            print("Error: No Token")
            return None

        headers = {"Authorization": f"Zoho-oauthtoken {token}"}
        # Asumiendo que el campo en Zoho se llama "Numero_Documento"
        params = {"criteria": f"(Numero_Documento:equals:{doc_number})"}

        try:
            response = requests.get(f"{self.base_url}/Contacts/search", headers=headers, params=params)
            
            if response.status_code == 200:
                data = response.json().get("data", [])
                if not data: return None
                
                raw = data[0]
                
                # Mapeo de los 26 Campos (Ajustar claves 'raw' según API real de Zoho)
                return {
                    "tipo_documento": raw.get("Tipo_Documento"),
                    "numero_documento": raw.get("Numero_Documento"),
                    "nombres": raw.get("First_Name"),
                    "primer_apellido": raw.get("Last_Name"),
                    "segundo_apellido": raw.get("Segundo_Apellido"), # Custom field
                    "fecha_nacimiento": raw.get("Date_of_Birth"),
                    "fecha_expedicion": raw.get("Fecha_Expedicion"),
                    "sexo_asignado": raw.get("Sexo"),
                    "departamento_residencia": raw.get("Mailing_State"),
                    "ciudad_residencia": raw.get("Mailing_City"),
                    "direccion": raw.get("Mailing_Street"),
                    "telefono": raw.get("Phone"),
                    "correo": raw.get("Email"),
                    "edad": raw.get("Edad"), # Saneamiento: calcular si null
                    "rango_edad": raw.get("Rango_Edad"),
                    "localidad_residencia": raw.get("Localidad"),
                    
                    # Campos Caracterización
                    "auto_reconocimiento_etnico": raw.get("Etnia"),
                    "jefe_hogar_zoho": raw.get("Jefe_Hogar"),
                    "discapacidad_zoho": raw.get("Discapacidad"),
                    "lgbti_zoho": raw.get("LGBTI"),
                    "tiene_sisben": raw.get("Tiene_Sisben"),
                    "grupo_sisben_a": raw.get("Sisben_A"),
                    "grupo_sisben_b": raw.get("Sisben_B"),
                    "grupo_sisben_c": raw.get("Sisben_C"),
                    "victima_trata": raw.get("Victima_Trata"),
                    "victima_violencia_genero": raw.get("Victima_Violencia")
                }
            return None
        except Exception as e:
            print(f"Error Zoho Search: {e}")
            return None
