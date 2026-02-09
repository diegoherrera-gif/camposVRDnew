import requests
from .zoho_oauth import ZohoOAuthService

class ZohoCRMClient:
    def __init__(self, oauth_service: ZohoOAuthService):
        self.oauth = oauth_service
        self.base_url = "https://www.zohoapis.com/crm/v2" 

    def _parse_date(self, date_str):
        from datetime import datetime
        if not date_str: return None
        try:
            return datetime.strptime(date_str, "%Y-%m-%d").date()
        except:
            return None

    def _safe_get(self, data, key, default=None):
        """
        Retorna el valor si la llave existe.
        Si la llave NO existe, retorna '[MISSING_KEY]'.
        Si la llave existe pero es None/Vacia, retorna None (o default).
        """
        if key not in data:
            return "[MISSING_KEY]"
        val = data.get(key)
        return val if val else default

    def search_contact_by_doc(self, doc_number: str):
        """
        Busca contacto por número de documento y retorna dict normalizado con los 26 campos.
        """
        token = self.oauth.get_valid_token()
        if not token:
            print("Error: No Token")
            return None

        headers = {"Authorization": f"Zoho-oauthtoken {token}"}
        
        # Strategy 1: Search by Criteria (Exact)
        params = {"criteria": f"(N_mero_de_identificaci_n:equals:{doc_number})"}
        
        data = []
        try:
            response = requests.get(f"{self.base_url}/Contacts/search", headers=headers, params=params)
            if response.status_code == 200:
                data = response.json().get("data", [])
        except: pass
        
        # Strategy 2: Global Search (Word) if Strategy 1 failed
        if not data:
            print(f"Criteria search failed for {doc_number}, trying global search...")
            try:
                # 'word' searches all fields. We must filter later.
                response = requests.get(f"{self.base_url}/Contacts/search?word={doc_number}", headers=headers)
                if response.status_code == 200:
                    candidates = response.json().get("data", [])
                    # Filter strictly by doc number to avoid partial matches
                    # Note: We check 'N_mero_de_identificaci_n' or 'Numero_de_Documento_1'
                    for c in candidates:
                         # Normalize keys (Zoho keys can vary)
                         doc_val = c.get("N_mero_de_identificaci_n") or c.get("Numero_de_Documento_1")
                         if doc_val and str(doc_val).strip() == str(doc_number).strip():
                             data = [c]
                             break
            except Exception as e:
                print(f"Global search error: {e}")

        if not data: return None
        
        raw = data[0]
        
        # Surname Logic: Split Last_Name if it contains spaces
        raw_lastname = self._safe_get(raw, "Last_Name")
        primer_apellido = raw_lastname
        segundo_apellido = self._safe_get(raw, "Segundo_Apellido") 
        
        if raw_lastname and raw_lastname != "[MISSING_KEY]" and " " in raw_lastname:
            parts = raw_lastname.split(" ", 1)
            primer_apellido = parts[0]
            if len(parts) > 1:
                segundo_apellido = parts[1]

        # AGE RANGE LOGIC
        rango_edad_calculado = self._calculate_age_range(raw.get("Edad"))

        # Usamos _safe_get para strings, .get() normal para tipos estrictos (Date/Bool)
        try:
            normalized_data = {
                "id": raw.get("id"), # DB Local PK (if using local ID) - WAIT. DB Local uses AutoInc. 
                                     # We map raw.get("id") -> zoho_id below.
                "zoho_id": raw.get("id"), # Explicit Mapping for User.zoho_id column
                "tipo_documento": self._safe_get(raw, "Tipo_de_documento"),
                "numero_documento": self._safe_get(raw, "N_mero_de_identificaci_n"),
                "nombres": self._safe_get(raw, "First_Name"),
                "primer_apellido": primer_apellido,
                "segundo_apellido": segundo_apellido, 
                
                # FECHAS (Strict)
                "fecha_nacimiento": self._parse_date(raw.get("Date_of_Birth")),
                "fecha_expedicion": self._parse_date(raw.get("Fecha_de_expedici_n")),
                
                "sexo_asignado": self._safe_get(raw, "Sexo_asignado_al_nacer"),
                "departamento_residencia": None, 
                "ciudad_residencia": self._safe_get(raw, "Ciudad_Municipio_de_residencia"),
                "direccion": self._safe_get(raw, "Direcci_n_de_residencia"),
                "telefono": self._safe_get(raw, "Mobile"), 
                "correo": self._safe_get(raw, "Email"),
                
                "edad": raw.get("Edad"),
                "rango_edad": rango_edad_calculado, # Calculated field overrides raw
                "localidad_residencia": raw.get("Localidad_de_residencia"),  
                
                # Campos de Caracterización
                "auto_reconocimiento_etnico": raw.get("Etnia"), 
                
                # BOOLEANS (Strict)
                "jefe_hogar_zoho": True if raw.get("Madre_cabeza_de_hogar") == "SÍ" else False,
                "discapacidad_zoho": True if raw.get("Tipo_de_discapacidad") else False,
                "lgbti_zoho": True if raw.get("LGBTI") == "SÍ" else False, 
                
                # Logic Sisben
                "tiene_sisben": True if (raw.get("Grupo_SISBEN_al_que_pertenece") or raw.get("SISBEN")) else False,
                "grupo_sisben_a": raw.get("Grupo_SISBEN_al_que_pertenece") or raw.get("SISBEN"), 
                
                "grupo_sisben_b": None, 
                "grupo_sisben_c": None,
                
                "victima_trata": True if raw.get("Victima_de_trata_de_personas") == "SÍ" else False,
                "victima_violencia_genero": True if raw.get("Victima_de_violencia_basada_en_genero") == "SÍ" else False
            }
            
            # Logic: If Ciudad is Bogota, Set Departamento to Bogota
            # Handle possibly MISSING_KEY value in check
            ciudad = normalized_data["ciudad_residencia"] or ""
            if "BOGOT" in str(ciudad).upper():
                 normalized_data["departamento_residencia"] = "BOGOTÁ, D.C."
            else:
                 normalized_data["departamento_residencia"] = self._safe_get(raw, "Departamento_de_residencia")
                 
            return normalized_data
        except Exception as e:
            print(f"Error Zoho Search: {e}")
            return None

    def _calculate_age_range(self, age):
        """
        Deriva el rango de edad basado en el valor numérico (o string numérico).
        Opciones:
        - JÓVEN ENTRE 18 Y 28 AÑOS
        - PERSONA ENTRE 29 Y 49 AÑOS
        - MAYOR DE 50 AÑOS
        """
        try:
            if not age: return None
            age_int = int(age)
            
            if 18 <= age_int <= 28:
                return "JÓVEN ENTRE 18 Y 28 AÑOS"
            elif 29 <= age_int <= 49:
                return "PERSONA ENTRE 29 Y 49 AÑOS"
            elif age_int >= 50:
                return "MAYOR DE 50 AÑOS"
            
            return None # Menor de 18 o fuera de rango lógica negocio
        except:
            return None

    def update_contact(self, record_id: str, data: dict):
        """
        Actualiza un contacto en CRM dada su ID y un diccionario de campos a actualizar.
        """
        token = self.oauth.get_valid_token()
        if not token:
            print("Error: No Token for Update")
            return False

        headers = {"Authorization": f"Zoho-oauthtoken {token}"}
        url = f"{self.base_url}/Contacts/{record_id}"
        
        # Zoho expects payload wrapped in {"data": [...]}
        payload = {"data": [data]}
        
        try:
            response = requests.put(url, headers=headers, json=payload)
            if response.status_code in [200, 201, 202]:
                resp_json = response.json()
                # Check specifics of response success 
                if resp_json.get("data") and resp_json["data"][0].get("status") == "success":
                    print(f"Update Success: {resp_json}")
                    return True
                else:
                    print(f"Update Failed (API Warning/Error): {resp_json}")
                    return False
            else:
                print(f"Update HTTP Error {response.status_code}: {response.text}")
                return False
        except Exception as e:
            print(f"Update Exception: {e}")
            return False
    def sync_vrd_record(self, contact_id: str, vrd_data: dict):
        """
        Busca el registro VRD vinculado al Contacto y lo actualiza con vrd_data.
        Si no existe, intenta crearlo (opcional, por ahora update).
        """
        token = self.oauth.get_valid_token()
        if not token:
            print("Error: No Token for VRD Sync")
            return False

        headers = {"Authorization": f"Zoho-oauthtoken {token}"}
        
        # 1. Buscar ID del registro VRD vinculado al Contacto
        # Usamos la búsqueda directa que funcionó en el test
        search_url = f"{self.base_url}/VRD/search"
        params = {"criteria": f"(Candiato:equals:{contact_id})"}
        
        vrd_id = None
        
        try:
            print(f"Searching VRD for Contact {contact_id}...")
            response = requests.get(search_url, headers=headers, params=params)
            if response.status_code == 200:
                data = response.json().get("data", [])
                if data:
                    vrd_id = data[0].get("id")
                    print(f"Found VRD Record: {vrd_id}")
            else:
                print(f"Zoho VRD Search Error: {response.text}")
        except Exception as e:
            print(f"Exception searching VRD: {e}")
            return False

        # 2. Si encontramos registro, actualizar
        if vrd_id:
            update_url = f"{self.base_url}/VRD/{vrd_id}"
            payload = {"data": [vrd_data]}
            
            try:
                print(f"Updating VRD {vrd_id} with {len(vrd_data)} fields...")
                resp_upd = requests.put(update_url, headers=headers, json=payload)
                
                if resp_upd.status_code in [200, 201, 202]:
                    r_json = resp_upd.json()
                    if r_json.get("data") and r_json["data"][0].get("status") == "success":
                        print("VRD Update SUCCESS")
                        return True
                    else:
                        print(f"VRD Update Failed Details: {r_json}")
                        return False
                else:
                    print(f"VRD Update HTTP Error: {resp_upd.text}")
                    return False
            except Exception as e:
                print(f"Exception updating VRD: {e}")
                return False
        else:
            print("No VRD record found. Creating new VRD record...")
            return self.create_vrd_record(contact_id, vrd_data)

    def create_vrd_record(self, contact_id: str, vrd_data: dict):
        """
        Crea un nuevo registro en el módulo VRD asociado al Contacto.
        """
        token = self.oauth.get_valid_token()
        if not token:
            print("Error: No Token for Create VRD")
            return False

        headers = {"Authorization": f"Zoho-oauthtoken {token}"}
        url = f"{self.base_url}/VRD" # Endpoint para crear

        # Preparar Payload
        # Campos Obligatorios: Name, Candiato (Lookup)
        # Nota: El API Name del lookup parece ser "Candiato" (sic) según pruebas previas
        
        # Generamos un nombre automático para el registro
        import datetime
        record_name = f"VRD - {datetime.date.today()} - {contact_id[-4:]}"
        
        # Merge de datos base + respuestas encuesta
        final_data = {
            "Name": record_name,
            "Candiato": contact_id, 
            **vrd_data
        }
        
        payload = {"data": [final_data]}

        try:
            print(f"Creating VRD for Contact {contact_id}...")
            response = requests.post(url, headers=headers, json=payload)
            
            if response.status_code in [200, 201]:
                r_json = response.json()
                if r_json.get("data") and r_json["data"][0].get("status") == "success":
                    new_id = r_json["data"][0].get("details", {}).get("id")
                    print(f"VRD Create SUCCESS. New ID: {new_id}")
                    return True
                else:
                    print(f"VRD Create Failed Details: {r_json}")
                    # Fallback check: "duplicate"
                    return False
            else:
                print(f"VRD Create HTTP Error: {response.text}")
                return False
        except Exception as e:
            print(f"Exception creating VRD: {e}")
            return False
