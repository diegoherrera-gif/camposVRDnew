import os
from services.zoho_crm import ZohoCRMClient
from services.zoho_oauth import ZohoOAuthService
from dotenv import load_dotenv

# Load Env
load_dotenv()

def diagnose_contact(doc_number):
    print(f"--- DIAGNOSING CONTACT: {doc_number} ---")
    
    # 1. Search in Zoho
    oauth = ZohoOAuthService()
    client = ZohoCRMClient(oauth)
    
    print("Searching in Zoho...")
    found = client.search_contact_by_doc(doc_number)
    
    if not found:
        print("❌ Contact NOT FOUND in Zoho.")
        return
    
    # 2. Analyze IDs
    print(f"✅ Contact Found: {found.get('nombres')} {found.get('primer_apellido')}")
    print(f"   ID (Local Mapped): {found.get('id')}")
    print(f"   Zoho ID (Explicit): {found.get('zoho_id')}")
    
    real_zoho_id = found.get("zoho_id") or found.get("id")
    
    if not real_zoho_id:
        print("❌ CRITICAL: No ID found in record data.")
        return
        
    print(f"   Target ID for Sync: {real_zoho_id}")
    
    # 3. Simulate VRD Sync
    print("Simulating VRD Sync...")
    payload = {
        "Nombre_de_VRD": "DIAGNOSTIC-TEST-" + doc_number,
        "Candiato": real_zoho_id,
        "Curso_blando": "Test Blando"
    }
    
    try:
        success = client.sync_vrd_record(real_zoho_id, payload)
        if success:
             print("✅ VRD Sync SUCCESS! (Record created/updated)")
        else:
             print("❌ VRD Sync FAILED (Check logs/permissions).")
    except Exception as e:
        print(f"❌ VRD Sync EXCEPTION: {e}")

if __name__ == "__main__":
    # Test with the ID from the screenshot or ask user
    # "1013662854" (from Screenshot 2)
    diagnose_contact("1013662854")
