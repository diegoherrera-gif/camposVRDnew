from services.zoho_oauth import ZohoOAuthService
import requests
import json
import os
import sys
from dotenv import load_dotenv

sys.path.append(os.getcwd())
load_dotenv()

def test_vrd_update():
    oauth = ZohoOAuthService()
    token = oauth.get_valid_token()
    headers = {"Authorization": f"Zoho-oauthtoken {token}"}
    
    # 1. Search for Jorge's Contact ID dynamically
    doc_jorje = "1052395820"
    print(f"Searching for Contact with doc: {doc_jorje}")
    
    # We need to use the Client to search effectively or just raw requests
    # Search Contact by N_mero_de_identificaci_n
    search_url = "https://www.zohoapis.com/crm/v2/Contacts/search"
    params = {"criteria": f"(N_mero_de_identificaci_n:equals:{doc_jorje})"}
    
    resp_c = requests.get(search_url, headers=headers, params=params)
    contact_id = None
    
    if resp_c.status_code == 200:
        data_c = resp_c.json().get("data", [])
        if data_c:
            contact_id = data_c[0].get("id")
            name = data_c[0].get("Full_Name")
            print(f"[FOUND] Contact: {name} | ID: {contact_id}")
        else:
            print("Contact not found.")
            return
    else:
        print(f"Error searching contact: {resp_c.text}")
        return 
    
    # 2. Find Related VRD Record
    # Try fetching via Related List
    print(f"Fetching VRD records for Contact {contact_id}...")
    url = f"https://www.zohoapis.com/crm/v2/Contacts/{contact_id}/VRD" # Trying 'VRD' relation name
    
    vrd_id = None
    
    try:
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            data = response.json().get("data", [])
            if data:
                vrd_id = data[0].get("id")
                print(f"[FOUND] Linked VRD Record ID: {vrd_id}")
            else:
                print("[INFO] No VRD records found via Related List 'VRD'.")
        else:
            print(f"[WARN] Failed to fetch related list 'VRD': {response.status_code}")
            # Try searching directly if relation name is different
            print("Attempting direct search on VRD module...")
            search_url = "https://www.zohoapis.com/crm/v2/VRD/search"
            # Criteria: Candiato (Lookup) equals Contact ID
            # Note: For lookups, syntax usually is (Field_Name:equals:ID)
            params = {"criteria": f"(Candiato:equals:{contact_id})"}
            resp_search = requests.get(search_url, headers=headers, params=params)
            
            if resp_search.status_code == 200:
                data_s = resp_search.json().get("data", [])
                if data_s:
                    vrd_id = data_s[0].get("id")
                    print(f"[FOUND] VRD Record via Search: {vrd_id}")
                else:
                    print("[INFO] No records found via search.")
            else:
                print(f"[ERROR] Search failed: {resp_search.text}")

    except Exception as e:
        print(f"Exception during search: {e}")
        return

    # 3. Update Record if found
    if vrd_id:
        # Verify Candidate Name to be sure
        print(f"Verifying record {vrd_id} ownership...")
        verify_url = f"https://www.zohoapis.com/crm/v2/VRD/{vrd_id}"
        resp_get = requests.get(verify_url, headers=headers)
        if resp_get.status_code == 200:
            rec_data = resp_get.json().get("data", [])[0]
            candidate_info = rec_data.get("Candiato", {})
            print(f"   -> Linked Candidate: {candidate_info}")
        
        print(f"Updating VRD Record {vrd_id} -> Primer_Empleo_Formal = 'SÍ'") # Trying Accented Uppercase
        update_url = f"https://www.zohoapis.com/crm/v2/VRD/{vrd_id}"
        
        # Payload
        payload = {
            "data": [
                {
                    "Primer_Empleo_Formal": "SÍ" # Changed from "Si" to "SÍ"
                }
            ]
        }
        
        try:
            resp_update = requests.put(update_url, headers=headers, json=payload)
            print(f"Update Status: {resp_update.status_code}")
            print(f"Update Response: {resp_update.text}")
        except Exception as e:
            print(f"Update Exception: {e}")
            
    else:
        print("Could not find a VRD record to update. Please verify manual creation or exact relation name.")

if __name__ == "__main__":
    test_vrd_update()
