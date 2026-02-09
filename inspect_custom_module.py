
import requests
from dotenv import load_dotenv
from services.zoho_oauth import ZohoOAuthService
from services.zoho_crm import ZohoCRMClient

load_dotenv()

def inspect_record():
    oauth = ZohoOAuthService()
    client = ZohoCRMClient(oauth)
    token = client.oauth.get_valid_token()
    headers = {"Authorization": f"Zoho-oauthtoken {token}"}
    
    record_id = "7204093000000905001"
    possible_names = ["CustomModule2s", "CustomModules2", "Custom_Module_2s"]

    for module in possible_names:
        url = f"{client.base_url}/{module}/{record_id}"
        print(f"Trying: {module} -> {url}")
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            print(f"\n[SUCCESS] Module is '{module}'")
            data = response.json()
            if data.get('data'):
                rec = data['data'][0]
                print("--- Record Fields ---")
                for k, v in rec.items():
                    print(f"{k}: {v}")
            break
        else:
            print(f"Failed ({response.status_code}): {response.text}")

if __name__ == "__main__":
    inspect_record()
