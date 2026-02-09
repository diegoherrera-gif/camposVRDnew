
import os
import requests
from dotenv import load_dotenv
from services.zoho_crm import ZohoCRMClient

load_dotenv()

from services.zoho_oauth import ZohoOAuthService

def list_modules():
    oauth = ZohoOAuthService()
    client = ZohoCRMClient(oauth)
    token = client.oauth.get_valid_token()
    headers = {"Authorization": f"Zoho-oauthtoken {token}"}
    
    names = ["Registro_B", "REGISTRO_B", "RegistroB", "Registro_1"]
    
    print("\n--- Checking Module Existence ---")
    for name in names:
        url = f"{client.base_url}/{name}?per_page=1"
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            print(f"[FOUND] Module '{name}' exists!")
            try:
                data = response.json()
                if data.get('data'):
                    print(f"   Sample Data Keys: {list(data['data'][0].keys())}")
            except: pass
        else:
            print(f"[MISSING] Module '{name}' returned {response.status_code}")

if __name__ == "__main__":
    list_modules()
