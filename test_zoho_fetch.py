from services.zoho_oauth import ZohoOAuthService
from services.zoho_crm import ZohoCRMClient
from dotenv import load_dotenv
import json
import requests

# Cargar variables de entorno (.env)
load_dotenv()

def test_fetch():
    doc_id = "1052389641"
    print(f"Probando búsqueda para documento: {doc_id}")
    
    oauth = ZohoOAuthService()
    client = ZohoCRMClient(oauth)
    
    try:
        # Intentar buscar
        result = client.search_contact_by_doc(doc_id)
        
        if result:
            print("\n¡ÉXITO! Datos encontrados:")
            print(json.dumps(result, indent=4, ensure_ascii=False))
        else:
            print("\nResult es None. Revisa el código de búsqueda.")
            
    except Exception as e:
        print(f"\nERROR durante la búsqueda: {e}")

if __name__ == "__main__":
    test_fetch()
