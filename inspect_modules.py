from services.zoho_oauth import ZohoOAuthService
import requests
import json
from dotenv import load_dotenv
import os
import sys

# Ensure we operate in the right directory
sys.path.append(os.getcwd())
load_dotenv()

def inspect_modules():
    oauth = ZohoOAuthService()
    token = oauth.get_valid_token()
    
    if not token:
        print("Error: Could not get token.")
        return

    url = "https://www.zohoapis.com/crm/v2/settings/modules"
    headers = {"Authorization": f"Zoho-oauthtoken {token}"}
    
    try:
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            modules = response.json().get("modules", [])
            print(f"Found {len(modules)} modules.")
            print("-" * 60)
            print(f"{'Module Name':<30} | {'API Name':<30} | {'ID'}")
            print("-" * 60)
            
            target_module = None
            
            for m in modules:
                print(f"{m.get('module_name'):<30} | {m.get('api_name'):<30} | {m.get('id')}")
                if "VRD" in m.get("api_name", "").upper() or "VRD" in m.get("module_name", "").upper():
                    target_module = m
            
            print("-" * 60)
            if target_module:
                print(f"Potential Target Found: {target_module.get('api_name')}")
            else:
                print("No obvious 'VRD' module found. Check list above.")
                
        else:
            print(f"Error fetching modules: {response.text}")
            
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    inspect_modules()
