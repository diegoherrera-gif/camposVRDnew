from services.zoho_oauth import ZohoOAuthService
from services.zoho_crm import ZohoCRMClient
import sys
import os
from dotenv import load_dotenv

sys.path.append(os.getcwd())
load_dotenv()

def inspect():
    try:
        print("Connecting to Zoho...")
        oauth = ZohoOAuthService()
        client = ZohoCRMClient(oauth)
        
        doc_id = "1105783649"
        print(f"Searching for {doc_id}...")
        
        # We need to access the raw data. 
        # Since search_contact_by_doc returns the mapped dict, 
        # let's replicate the search logic here to get the RAW data.
        
        import requests
        token = oauth.get_valid_token()
        headers = {"Authorization": f"Zoho-oauthtoken {token}"}
        params = {"criteria": f"(N_mero_de_identificaci_n:equals:{doc_id})"}
        
        url = "https://www.zohoapis.com/crm/v2/Contacts/search"
        response = requests.get(url, headers=headers, params=params)
        
        if response.status_code == 200:
            data = response.json().get("data", [])
            if data:
                raw = data[0]
                keys = sorted(list(raw.keys()))
                print("\n--- ALL KEYS ---")
                for k in keys:
                    print(k)
                
                print("\n--- RELEVANT VALUES ---")
                keywords = ['mobile', 'celular', 'phone', 'etnia', 'sisben', 'localidad', 'segundo', 'apellido', 'sexo']
                for k in keys:
                    if any(x in k.lower() for x in keywords):
                        print(f"{k}: {raw[k]}")
            else:
                print("No data found.")
        else:
            print(f"Error: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    inspect()
