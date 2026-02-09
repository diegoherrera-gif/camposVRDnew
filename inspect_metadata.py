from services.zoho_oauth import ZohoOAuthService
import requests
import sys
import os
from dotenv import load_dotenv
import json

sys.path.append(os.getcwd())
load_dotenv()

def inspect_metadata():
    try:
        print("Connecting to Zoho Metadata API...")
        oauth = ZohoOAuthService()
        token = oauth.get_valid_token()
        
        if not token:
            print("Error: Could not get token.")
            return

        headers = {"Authorization": f"Zoho-oauthtoken {token}"}
        url = "https://www.zohoapis.com/crm/v2/settings/fields?module=Contacts"
        
        print(f"Fetching metadata from {url}...")
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            fields = response.json().get("fields", [])
            print(f"\n--- FOUND {len(fields)} FIELDS ---")
            
            # Keywords to search for
            targets = ["localidad", "etnia", "pertenencia", "residencia", "sisben", "bogo"]
            
            print(f"Searching for keywords: {targets}\n")
            
            found_count = 0
            for f in fields:
                label = f.get("field_label", "N/A")
                api_name = f.get("api_name", "N/A")
                
                # Check for matches
                match = False
                for t in targets:
                    if t.lower() in label.lower() or t.lower() in api_name.lower():
                        match = True
                        break
                
                if match:
                    print(f"LABEL: {label:30} | API_NAME: {api_name}")
                    found_count += 1
            
            if found_count == 0:
                print("No matches found for keywords.")
                
        else:
            print(f"Error: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    inspect_metadata()
