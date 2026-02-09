from database import SessionLocal
from api.routes import init_session
from models import User
import sys
import os

# Ensure we can import from current directory
sys.path.append(os.getcwd())

db = SessionLocal()
try:
    print("Testing init_session logic...")
    doc_id = "1105783649"
    data = {"numero_documento": doc_id}
    
    # Check if user already exists and delete to force Zoho fetch
    existing = db.query(User).filter(User.numero_documento == doc_id).first()
    if existing:
        print("User exists locally. Deleting to test Zoho fetch...")
        db.delete(existing)
        db.commit()
    
    print(f"Calling init_session with {data}")
    result = init_session(data, db)
    # The print inside zoho_crm.py will happen during this call
    print("Result:", result)

except Exception as e:
    print("Caught Exception:", e)
    import traceback
    traceback.print_exc()
finally:
    db.close()
