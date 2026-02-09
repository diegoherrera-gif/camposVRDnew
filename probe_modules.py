from services.zoho_oauth import ZohoOAuthService
import requests
import sys
import os
from dotenv import load_dotenv

sys.path.append(os.getcwd())
load_dotenv()

def probe_modules():
    oauth = ZohoOAuthService()
    token = oauth.get_valid_token()
    
    if not token:
        print("Error: Could not get token.")
        return

    headers = {"Authorization": f"Zoho-oauthtoken {token}"}
    
    # List of candidates to try
    candidates = ["VRD_IA", "VRD", "CustomModule5", "CustomModule1", "CustomModule2", "Prueba"]
    
    print("Probing candidates for Custom Module...")
    
    for module in candidates:
        url = f"https://www.zohoapis.com/crm/v2/{module}"
        try:
            # Try to get 1 record (max=1)
            response = requests.get(url, headers=headers, params={"per_page": 1})
            
            if response.status_code == 200:
                print(f"[SUCCESS] Module '{module}' exists! Status: 200")
                data = response.json()
                if "data" in data and len(data["data"]) > 0:
                    print(f"   -> Found record ID: {data['data'][0].get('id')}")
                    # Print keys to confirm fields
                    print(f"   -> Sample Keys: {list(data['data'][0].keys())[:5]}...")
                return
            else:
                print(f"[FAILED] Module '{module}': {response.status_code} - {response.json().get('code')}")
                
        except Exception as e:
            print(f"Error checking {module}: {e}")

if __name__ == "__main__":
    probe_modules()
