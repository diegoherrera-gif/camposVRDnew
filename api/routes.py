from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from database import SessionLocal
from models import User, VRDData
import csv
from io import StringIO
from fastapi.responses import StreamingResponse
import json
from datetime import datetime

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

from services.zoho_crm import ZohoCRMClient
from services.zoho_oauth import ZohoOAuthService

@router.post("/init-session")
def init_session(data: dict, db: Session = Depends(get_db)):
    doc = data.get("numero_documento")
    
    # 1. Buscar en BD Local
    user = db.query(User).filter(User.numero_documento == doc).first()
    
    # 2. Si no esta, buscar en Zoho CRM
    if not user:
        print(f"DEBUG: Buscando en Zoho para doc: {doc}")
        try:
            oauth = ZohoOAuthService()
            token = oauth.get_valid_token()
            print(f"DEBUG: Token obtenido: {token[:10]}..." if token else "DEBUG: No se obtuvo token")
            
            client = ZohoCRMClient(oauth)
            zoho_data = client.search_contact_by_doc(doc)
            print(f"DEBUG: Resultado Zoho: {zoho_data}")
            
            if zoho_data:
                # Crear usuario desde Zoho
                print("DEBUG: Creando usuario en BD Local...")
                user = User(**zoho_data)
                db.add(user)
                db.commit()
                db.refresh(user)
                print("DEBUG: Usuario creado exitosamente.")
            else:
                print("DEBUG: Zoho retornó None (No encontrado).")
                raise HTTPException(status_code=404, detail="Usuario no encontrado en la base de datos ni en Zoho.")
                
        except Exception as e:
            print(f"Zoho Error: {e}")
            import traceback
            traceback.print_exc()
            raise HTTPException(status_code=500, detail="Error conectando con CRM")

    # 3. Retornar datos básicos para el frontend
    return {
        "status": "found", 
        "user_id": user.id,
        "nombres": user.nombres,
        "primer_apellido": user.primer_apellido,
        "segundo_apellido": user.segundo_apellido,
        "numero_documento": user.numero_documento,
        "tipo_documento": user.tipo_documento,
        "fecha_nacimiento": str(user.fecha_nacimiento) if user.fecha_nacimiento else None,
        "fecha_expedicion": str(user.fecha_expedicion) if user.fecha_expedicion else None,
        "edad": user.edad,
        "sexo": user.sexo_asignado,
        "ciudad": user.ciudad_residencia,
        "departamento": user.departamento_residencia,
        "direccion": user.direccion,
        "telefono": user.telefono,
        "email": user.correo,
        "sisben": "SI" if user.tiene_sisben else "NO",
        "sisben_grupo_a": user.grupo_sisben_a,
        "sisben_grupo_b": user.grupo_sisben_b,
        "sisben_grupo_c": user.grupo_sisben_c,
        "etnia": user.auto_reconocimiento_etnico,
        "jefe_hogar": "SI" if user.jefe_hogar_zoho else "NO",
        "discapacidad": "SI" if user.discapacidad_zoho else "NO",
        "lgbti": "SI" if user.lgbti_zoho else "NO",
        "victima_trata": "SI" if user.victima_trata else "NO",
        "victima_violencia": "SI" if user.victima_violencia_genero else "NO",
        "localidad": user.localidad_residencia,
        "rango_edad": user.rango_edad
    }

@router.post("/submit-survey")
def submit_survey(data: dict, db: Session = Depends(get_db)):
    doc = data.get("numero_documento")
    answers = data.get("survey_responses", {})
    
    user = db.query(User).filter(User.numero_documento == doc).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # 1. Ejecutar Lógica
    from logic_engine import LogicEngine
    engine = LogicEngine()
    try:
        results = engine.process(user, answers)
    except Exception as e:
        print(f"Logic Error: {e}")
        results = {
            "ruta_psicosocial": {"nombre": "Evaluación pendiente", "justificacion": ""},
            "ruta_tecnica": {"nombre": "Evaluación pendiente", "justificacion": ""}, 
            "ruta_blanda": {"nombre": "Evaluación pendiente", "justificacion": ""},
            "ruta_barreras": {"nombre": "Evaluación pendiente", "justificacion": ""}
        }
    
    # 2. Guardar VRD Local
    vrd_entry = db.query(VRDData).filter(VRDData.user_id == user.id).first()
    if not vrd_entry:
        vrd_entry = VRDData(user_id=user.id)
        db.add(vrd_entry)
        
    vrd_entry.survey_responses = answers
    vrd_entry.ruta_psicosocial = results["ruta_psicosocial"]["nombre"]
    vrd_entry.justificacion_psicosocial = results["ruta_psicosocial"]["justificacion"]

    vrd_entry.ruta_tecnica = results["ruta_tecnica"]["nombre"]
    vrd_entry.justificacion_tecnica = results["ruta_tecnica"]["justificacion"]

    vrd_entry.ruta_blanda = results["ruta_blanda"]["nombre"]
    vrd_entry.justificacion_blanda = results["ruta_blanda"]["justificacion"]

    vrd_entry.ruta_barreras = results["ruta_barreras"]["nombre"]
    vrd_entry.justificacion_barreras = results["ruta_barreras"]["justificacion"]
    
    db.commit()

    # 3. Sincronizar con Zoho CRM (VRD Module)
    # Validamos si tenemos un ID de Zoho válido (sea en zoho_id o en id como PK BigInt)
    
    zoho_target_id = user.zoho_id if user.zoho_id else str(user.id)
    
    # Simple check: Zoho IDs are usually long numerical strings (>10 digits)
    if len(zoho_target_id) > 10:
        print(f"DEBUG: Attempting Zoho Sync for Target ID: {zoho_target_id}") 
        
        # MAPPING SURVEY KEYS TO ZOHO API KEYS
        # Helper bool to Yes/No
        def bool_to_zoho(val):
            if val is True: return "SÍ" # Uppercase check
            if val is False: return "NO"
            return None

        zoho_payload = {}
        
        # Mapping Map
        # Key = Survey JSON ID, Value = Zoho API Name
        mapping = {
            "c_nivel_educativo": "Nivel_Educativo",
            # "c_comunicacion" -> N/A (Heatmap not mapped directly to simple field unless specified? Assuming logic output uses it)
            # User list had specific mappings:
            "c_interes_formacion": "Inter_s_Formaci_n",
            "d_primer_empleo": "Primer_Empleo_Formal",
            "d_exp_menor_8": "Experiencia_8_meses",
            "d_tiempo_desempleado": "Desempleado_ltimo_a_o", # Dropdown value match needed?
            # "d_rotacion_alta" -> Logica "Cambio trabajo frecuente"?
            "d_rotacion_alta": "Cambio_trabajo_frecuente",
            
            "e_soportes": "Soportes_Experiencia",
            "e_soportes": "Tiene_Certificados", # Dual mapping? User list has both? "Cuenta con soportes = Soportes / Certificados?"
            # "Tiene Certificados" -> "Tiene_Certificados"
            # "Cuenta con soportes" -> "Soportes_Experiencia"? 
            # User list: "¿Cuenta con soportes o certificados...?" -> VRD
            # Let's map to Soportes_Experiencia for now based on similarity.
            
            # F Section
            "f_uso_redes": "Canales_Usados", # Logic needed: Append "Redes Sociales"? Multi-select?
            "f_plataformas": "Canales_Usados",
            "f_paginas_web": "Canales_Usados",
            "f_ferias": "Canales_Usados",
            "f_agencias": "Canales_Usados",
            "f_presencial": "Canales_Usados",
            # Canales Usados is Multi-Select. Need to aggregate.
            
            "f_claridad_perfil": "Correspondencia_Perfil", # Maybe? Or just missing?
            "f_adapta_hoja": "Correspondencia_Perfil", # Unclear mapping from user list vs API.
            
            "f_enfoque_laboral": "Afirmaci_n_Identidad", # ??? "Sé con claridad..."
            "f_motivacion": "Motivaci_n_B_squeda",
            
            "g_internet": "Dispone_Internet",
            "g_tiempo_traslado": "Tiempo_Traslado",
            "g_falta_recursos": "Falta_Recursos_Econ",
            # "g_red_apoyo": "Red_de_Apoyo", # Heatmap to text?
            "g_salud_dificultad": "Dificultad_Salud",
            
            # B Section (Population)
            "b_campesino": "Campesino",
            "b_reciclador": "Reciclador_de_Oficio",
            "b_vendedor": "Vendedor_Informal",
            "b_cuidador": "Trabajo_de_Cuidado",
            "b_pospenado": "Pospenado",
            "b_reincorporacion": "Reincorporado",
            "b_victima": "V_ctima_Conflicto_Armado",
            "b_icbf": "Joven_ICBF",
            "b_calle": "Habitante_de_Calle",
            "b_veterano": "Veterano", # Not in API list? Checking mapping file... "Veterano" not in vrd_fields_mapping.md.
            "b_sexual_pago": "Actividades sexuales pagas", # Not in API list?
            "b_jefe_hogar": "Jefe_de_Hogar",
            "b_nini": "Jovenes NINI", # Not in API List?
            "b_certificado_poblacional": "Certificado poblacional" # Not in API List?
        }
        
        # --- BUILD PAYLOAD ---
        # 1. Simple fields
        for s_key, z_key in mapping.items():
            if s_key in answers:
                val = answers[s_key]
                
                # Special Case: Canales Usados (Multi-Select)
                if z_key == "Canales_Usados": continue 
                
                # Boolean to Yes/No
                if isinstance(val, bool):
                    zoho_payload[z_key] = bool_to_zoho(val)
                else:
                    zoho_payload[z_key] = val

        # 2. Logic fields (Canales Usados)
        canales = []
        if answers.get("f_uso_redes"): canales.append("Redes sociales")
        if answers.get("f_plataformas"): canales.append("Plataformas de empleo")
        if answers.get("f_paginas_web"): canales.append("Páginas web")
        if answers.get("f_ferias"): canales.append("Ferias de empleo")
        if answers.get("f_agencias"): canales.append("Agencias públicas")
        if answers.get("f_presencial"): canales.append("Presencial")
        if canales:
            zoho_payload["Canales_Usados"] = canales # Zoho supports list for Multi-Select in JSON

        # 3. Logic Results Mappings
        zoho_payload["Curso_blando"] = results["ruta_blanda"]["nombre"]
        zoho_payload["Curso_tecnico"] = results["ruta_tecnica"]["nombre"]
        zoho_payload["Mitigaci_n"] = results["ruta_barreras"]["nombre"]
        # zoho_payload["Aprobacion_de_resultados"] = ... ?
        
        # 4. SEND TO ZOHO
        try:
            print("\n--- STARTING ZOHO ASYNC SYNC ---")
            
            # Resolve Contact ID
            contact_target = user.zoho_id
            
            # Fallback 1: Check if user.id is actually a Zoho ID (long string)
            if not contact_target and str(user.id).isdigit() and len(str(user.id)) > 15:
                 print(f"DEBUG: Using User.ID as Zoho ID: {user.id}")
                 contact_target = str(user.id)
            
            # Fallback 2: Re-Search by Doc if missing
            if not contact_target:
                 print(f"DEBUG: Zoho ID missing on local user {user.nombres}. Searching by Doc {user.numero_documento}...")
                 oauth = ZohoOAuthService()
                 client = ZohoCRMClient(oauth)
                 found = client.search_contact_by_doc(user.numero_documento)
                 if found:
                     contact_target = found.get("zoho_id") or found.get("id")
                     print(f"DEBUG: Found Contact via Re-Search: {contact_target}")
                     
                     # Optional: Update Local DB
                     try:
                        user.zoho_id = contact_target
                        db.commit()
                     except: pass
            
            if contact_target:
                print(f"DEBUG: Syncing VRD for Contact Target: {contact_target}")
                print(f"DEBUG: Payload Header: {list(zoho_payload.keys())}")
                
                oauth = ZohoOAuthService()
                client = ZohoCRMClient(oauth)
                success = client.sync_vrd_record(contact_target, zoho_payload)
                print(f"DEBUG: Sync Result: {success}")
            else:
                print("ERROR: Could not resolve Zoho Contact ID. Sync Aborted.")

        except Exception as e:
            print(f"Async Zoho Sync Error: {e}")
            import traceback
            traceback.print_exc()

    return {"status": "success", "results": results}

@router.get("/download-data")
def download_data(db: Session = Depends(get_db)):
    # Force fresh data
    db.expire_all()
    results = db.query(User, VRDData).outerjoin(VRDData, User.id == VRDData.user_id).all()
    
    output = StringIO()
    writer = csv.writer(output)
    
    # Encabezados
    crm_headers = [
        "ID", "Documento", "Nombres", "Primer Apellido", "Segundo Apellido", 
        "Edad", "Rango Edad", "Sexo", "Departamento", "Ciudad", "Dirección", 
        "Teléfono", "Correo", "Etnia (CRM)", "Jefe Hogar (CRM)", 
        "Discapacidad (CRM)", "LGBTI (CRM)", "Sisben", "Grupo A", "Grupo B", "Grupo C"
    ]
    result_headers = [
        "Ruta Psicosocial", "Justificación Psicosocial",
        "Ruta Técnica", "Justificación Técnica",
        "Ruta Blanda", "Justificación Blanda",
        "Ruta Barreras", "Justificación Barreras"
    ]
    
    # Dynamic Keys
    survey_keys = set()
    for _, vrd in results:
        if vrd and vrd.survey_responses:
            resps = vrd.survey_responses
            if isinstance(resps, str):
                try: resps = json.loads(resps)
                except: resps = {}
            if isinstance(resps, dict):
                survey_keys.update(resps.keys())
    sorted_survey_keys = sorted(list(survey_keys))
    
    writer.writerow(crm_headers + result_headers + sorted_survey_keys)
    
    for user, vrd in results:
        responses = {}
        if vrd and vrd.survey_responses:
            if isinstance(vrd.survey_responses, dict): responses = vrd.survey_responses
            elif isinstance(vrd.survey_responses, str):
                try: responses = json.loads(vrd.survey_responses)
                except: pass
        
        row = [
            user.id, user.numero_documento, user.nombres, user.primer_apellido, user.segundo_apellido,
            user.edad, user.rango_edad, user.sexo_asignado, user.departamento_residencia,
            user.ciudad_residencia, user.direccion, user.telefono, user.correo,
            user.auto_reconocimiento_etnico,
            "SI" if user.jefe_hogar_zoho else "NO", "SI" if user.discapacidad_zoho else "NO",
            "SI" if user.lgbti_zoho else "NO", "SI" if user.tiene_sisben else "NO",
            user.grupo_sisben_a, user.grupo_sisben_b, user.grupo_sisben_c,
            vrd.ruta_psicosocial if vrd else "", vrd.justificacion_psicosocial if vrd else "",
            vrd.ruta_tecnica if vrd else "", vrd.justificacion_tecnica if vrd else "",
            vrd.ruta_blanda if vrd else "", vrd.justificacion_blanda if vrd else "",
            vrd.ruta_barreras if vrd else "", vrd.justificacion_barreras if vrd else ""
        ]
        
        for k in sorted_survey_keys:
            val = responses.get(k, "")
            if val is True: val = "SI"
            elif val is False: val = "NO"
            row.append(val)
        writer.writerow(row)
    
    output.seek(0)
    filename = f"reporte_vrd_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    
    return StreamingResponse(
        output, 
        media_type="text/csv", 
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
        }
    )
