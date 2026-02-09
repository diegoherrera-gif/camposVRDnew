import requests

TOKEN = "1000.ba231a60c7de5bb6250e449dfa5715ac.c5f3299cea55f84756e4fb7310bba83e"
URL = "https://www.zohoapis.com/crm/v2/users/me"

headers = {
    "Authorization": f"Zoho-oauthtoken {TOKEN}"
}

try:
    print(f"Probando token...")
    response = requests.get(URL, headers=headers)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
    
    if response.status_code == 200:
        print("¡ÉXITO! Es un Access Token válido.")
    else:
        print("FALLO atutenticación o permisos.")
        
except Exception as e:
    print(f"Error de conexión: {e}")
