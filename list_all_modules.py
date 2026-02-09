
import requests
from dotenv import load_dotenv
from services.zoho_oauth import ZohoOAuthService
from services.zoho_crm import ZohoCRMClient

load_dotenv()

def list_modules():
    oauth = ZohoOAuthService()
    client = ZohoCRMClient(oauth)
    token = client.oauth.get_valid_token()
    headers = {"Authorization": f"Zoho-oauthtoken {token}"}
    
    url = f"{client.base_url}/settings/modules"
    response = requests.get(url, headers=headers)
    
    if response.status_code == 200:
        data = response.json()
        print("\n--- Available Modules ---")
        for module in data.get('modules', []):
            print(f"Display Name: {module.get('module_name')} | API Name: {module.get('api_name')} | ID: {module.get('id')}")
    else:
        print(f"Error fetching modules: {response.text}")

if __name__ == "__main__":
    list_modules()
