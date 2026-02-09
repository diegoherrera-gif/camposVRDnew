from services.zoho_oauth import ZohoOAuthService
from services.zoho_crm import ZohoCRMClient
import sys
import os
from dotenv import load_dotenv

sys.path.append(os.getcwd())
load_dotenv()

def test_update():
    try:
        print("Connecting to Zoho...")
        oauth = ZohoOAuthService()
        client = ZohoCRMClient(oauth)
        
        doc_id = "1105783649"
        print(f"Searching for {doc_id} to get ID...")
        
        # First search to get the ID
        user_data = client.search_contact_by_doc(doc_id)
        
        if not user_data or not user_data.get("id"):
            print("Error: Could not find user or ID.")
            return

        user_id = user_data["id"]
        print(f"User Found! ID: {user_id}")
        
        # Now update Primer_Empleo_Formal
        # Using a dummy value, e.g. "Si" or "No" depending on field validation.
        # User requested to test with this field. Assuming "Si" is a valid option or it's a text field.
        # If it's a picklist, we need a valid value.
        # Based on typical YES/NO, let's try "Si" first. 
        # CAUTION: If it's a picklist, value must match exactly. 
        # Checking user provided image... "Primer_Empleo_Formal" -> Lista de seleccion.
        # We don't know the options. Usually "SI" / "NO" or "Si" / "No".
        
        update_data = {
            "Primer_Empleo_Formal": "Si" 
        }
        
        print(f"Attempting to update Primer_Empleo_Formal to 'Si' for ID {user_id}...")
        
        success = client.update_contact(user_id, update_data)
        
        if success:
            print(">>> UPDATE SUCCESSFUL! Check Zoho CRM.")
        else:
            print(">>> UPDATE FAILED.")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_update()
