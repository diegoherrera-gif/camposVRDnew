from services.zoho_oauth import ZohoOAuthService
import requests
import json
import sys
import os
from dotenv import load_dotenv

sys.path.append(os.getcwd())
load_dotenv()

def inspect_vrd_metadata():
    oauth = ZohoOAuthService()
    token = oauth.get_valid_token()
    headers = {"Authorization": f"Zoho-oauthtoken {token}"}
    
    # Module API Name confirmed as 'VRD'
    module_api_name = "VRD"
    
    print(f"Fetching metadata for module: {module_api_name}...")
    url = f"https://www.zohoapis.com/crm/v2/settings/fields?module={module_api_name}"
    
    try:
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            fields = response.json().get("fields", [])
            target_field = "Primer_Empleo_Formal"
            
            found = False
            for f in fields:
                if f.get("api_name") == target_field:
                    found = True
                    print(f"\n[FIELD FOUND] {target_field}")
                    print(f"Data Type: {f.get('data_type')}")
                    
                    pick_opts = f.get("pick_list_values", [])
                    if pick_opts:
                        print("Valid Options:")
                        for opt in pick_opts:
                            print(f" - '{opt.get('display_value')}' (Actual value to send: '{opt.get('actual_value')}')")
                    else:
                        print("No picklist values found (is it a text field?).")
                    break
            
            if not found:
                print(f"Field {target_field} not found in {module_api_name}.")
                
        else:
            print(f"Error: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    inspect_vrd_metadata()
