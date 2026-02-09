from services.zoho_oauth import ZohoOAuthService
import requests
import sys
import os
import json
from dotenv import load_dotenv

sys.path.append(os.getcwd())
load_dotenv()

def inspect_record():
    oauth = ZohoOAuthService()
    token = oauth.get_valid_token()
    headers = {"Authorization": f"Zoho-oauthtoken {token}"}
    
    # ID found in previous step
    record_id = "7204093000000887131"
    url = f"https://www.zohoapis.com/crm/v2/VRD/{record_id}"
    
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        data = response.json().get("data", [])[0]
        print(json.dumps(data, indent=2))
    else:
        print(f"Error: {response.text}")

if __name__ == "__main__":
    inspect_record()
