
import requests
import json
from dotenv import load_dotenv
from services.zoho_oauth import ZohoOAuthService
from services.zoho_crm import ZohoCRMClient

load_dotenv()

def check_layouts():
    oauth = ZohoOAuthService()
    client = ZohoCRMClient(oauth)
    token = client.oauth.get_valid_token()
    headers = {"Authorization": f"Zoho-oauthtoken {token}"}
    
    url = f"{client.base_url}/settings/layouts?module=Contacts"
    print(f"Fetching layouts: {url}")
    
    response = requests.get(url, headers=headers)
    
    if response.status_code == 200:
        data = response.json()
        print("\n--- Layouts Data ---")
        # Recursively search for "Registro" or "related_lists" in the JSON
        # related lists are usually under sections -> related_lists
        # but in V2 API they are under `settings/related_lists` which failed.
        # But maybe they are in layout?
        # Layouts contains sections and fields.
        # Let's dump the first layout
        if data.get('layouts'):
            l = data['layouts'][0]
            print(f"Layout Name: {l.get('name')}")
            # print(json.dumps(l, indent=2)) 
            # Searching for any field that might link to Registro
            # Or searching string "Registro" in the dump
            s = json.dumps(l)
            if "Registro" in s:
                print("FOUND 'Registro' in Layout!")
                # Extract surroundings
                idx = s.find("Registro")
                print(s[idx-100:idx+100])
            else:
                 print("Not found 'Registro' inside Layout fields.")
                 
    else:
        print(f"Error: {response.text}")

if __name__ == "__main__":
    check_layouts()
