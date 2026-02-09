
import requests
import json
from dotenv import load_dotenv
from services.zoho_oauth import ZohoOAuthService
from services.zoho_crm import ZohoCRMClient
import datetime

load_dotenv()

def debug_create_vrd():
    client = ZohoCRMClient(ZohoOAuthService())
    token = client.oauth.get_valid_token()
    headers = {"Authorization": f"Zoho-oauthtoken {token}"}
    
    # 1. Bypass Search - Use known debug ID
    contact_id = "7204093000000833002"
    doc_num = "1013662854"
    print(f"Using Hardcoded Contact ID: {contact_id}")

    # 2. Try Create VRD
    print("\nAttempting to CREATE VRD record...")
    
    url = f"{client.base_url}/VRD"
    record_name = f"DEBUG-VRD-{datetime.date.today()}"
    
    # Test different field names for the lookup
    # Usually "Candidate", "Candiato", "Contact_Name", "Name" (if linked via name?)
    # "Candiato" (sic) was used in existing code
    
    payload_data = {
        "Name": record_name,
        "Candiato": contact_id,
        "Puntuaci_n": 100 # Dummy data
    }
    
    print(f"Payload: {json.dumps(payload_data, indent=2)}")
    
    resp_create = requests.post(url, headers=headers, json={"data": [payload_data]})
    
    print("\n--- Create Response ---")
    print(f"Status: {resp_create.status_code}")
    print(resp_create.text)

if __name__ == "__main__":
    debug_create_vrd()
