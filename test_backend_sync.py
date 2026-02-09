import requests
import json

def test_submission():
    doc = "1052395820"
    url = "http://localhost:8000/submit-survey"
    
    # 1. Initialize Session (Creates local user from Zoho)
    print("Initializing Session...")
    resp = requests.post("http://localhost:8000/init-session", json={"numero_documento": doc})
    if resp.status_code != 200:
        print(f"Init Failed: {resp.text}")
        return

    # 2. Submit Survey
    url = "http://localhost:8000/submit-survey"
    
    # Payload similar to what frontend sends
    payload = {
        "numero_documento": doc,
        "survey_responses": {
            # C Section
            "c_nivel_educativo": "Técnico",
            "c_interes_formacion": True,
            # D Section
            "d_primer_empleo": False, 
            "d_exp_menor_8": True,
            "d_rotacion_alta": False,
            # E Section
            "e_soportes": True,
            # F Section
            "f_uso_redes": True,
            "f_plataformas": True,
            "f_paginas_web": True, # New field
            "f_ferias": False, # New field
            "f_presencial": True,
            "f_motivacion": "Motivado y activo",
            # G Section
            "g_internet": True,
            "g_tiempo_traslado": "Menos de 30 min",
            "g_falta_recursos": "No",
            # B Section (Pop)
            "b_campesino": False,
            "b_reciclador": False,
            "b_vendedor": True, # Boolean
            "b_victima": False
        }
    }
    
    print("Sending Survey Submission...")
    try:
        resp = requests.post(url, json=payload)
        if resp.status_code == 200:
            print("Submission Accepted!")
            print(json.dumps(resp.json(), indent=2))
        else:
            print(f"Error: {resp.status_code} - {resp.text}")
    except Exception as e:
        print(f"Connection Error: {e}")
        print("Make sure main.py is running!")

if __name__ == "__main__":
    test_submission()
