
import requests
from dotenv import load_dotenv
from services.zoho_oauth import ZohoOAuthService
from services.zoho_crm import ZohoCRMClient

load_dotenv()

def list_related():
    oauth = ZohoOAuthService()
    client = ZohoCRMClient(oauth)
    token = client.oauth.get_valid_token()
    headers = {"Authorization": f"Zoho-oauthtoken {token}"}
    
    # Try fetching related lists for Contacts
    url = f"{client.base_url}/settings/related_lists?module=Contacts"
    response = requests.get(url, headers=headers)
    
    if response.status_code == 200:
        data = response.json()
        print("\n--- Related Lists for Contacts ---")
        for rl in data.get('related_lists', []):
            print(f"Display: {rl.get('display_label')} | API Name: {rl.get('api_name')} | Module: {rl.get('module')}")
    else:
        print(f"Error fetching related lists: {response.text}")

        # Fallback: Check CustomModule 1-5
        print("\n--- Brute Checking Custom Modules ---")
        for i in range(1, 10):
            cm_name = f"CustomModule{i}"
            url_cm = f"{client.base_url}/{cm_name}?per_page=1"
            resp_cm = requests.get(url_cm, headers=headers)
            if resp_cm.status_code == 200:
                 print(f"[FOUND] {cm_name} exists!")
                 try:
                     lbl = resp_cm.json()['data'][0].get('Name', 'Unknown')
                     print(f"   Sample Record Name: {lbl}")
                 except: pass

if __name__ == "__main__":
    list_related()
