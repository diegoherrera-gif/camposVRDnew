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

@router.post("/init-session")
def init_session(data: dict, db: Session = Depends(get_db)):
    doc = data.get("numero_documento")
    user = db.query(User).filter(User.numero_documento == doc).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {"status": "found", "user_id": user.id}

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
    
    # 2. Guardar VRD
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
