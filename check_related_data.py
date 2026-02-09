
import requests
from dotenv import load_dotenv
from services.zoho_oauth import ZohoOAuthService
from services.zoho_crm import ZohoCRMClient

load_dotenv()

def check_structure():
    oauth = ZohoOAuthService()
    client = ZohoCRMClient(oauth)
    token = client.oauth.get_valid_token()
    headers = {"Authorization": f"Zoho-oauthtoken {token}"}
    
    contact_id = "7204093000000833002"
    guesses = [
        "Registro", "Registros", "Registry", "Registrations",
        "Registro_B", "REGISTRO_B", "RegistroB",
        "CustomModule1", "CustomModule2", "CustomModule3", "CustomModule4"
    ]
    
    print(f"\n--- Checking Related Lists for Contact {contact_id} ---")
    
    for relation in guesses:
        url = f"{client.base_url}/Contacts/{contact_id}/{relation}"
        response = requests.get(url, headers=headers)
        
        status = response.status_code
        print(f"Checking '{relation}': Status {status}")
        
        if status == 200:
            data = response.json()
            if data.get("data"):
                print(f"   [SUCCESS] Found {len(data['data'])} records!")
                first = data['data'][0]
                print(f"   Sample keys: {list(first.keys())}")
                print(f"   Localidad?: {first.get('Localidad_de_residencia')}")
                print(f"   Etnia?: {first.get('Etnia')}")
                return # Found it!

if __name__ == "__main__":
    check_structure()
