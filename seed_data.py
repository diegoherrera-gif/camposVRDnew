from database import SessionLocal, engine, Base
from models import User
from datetime import date

# 1. Crear tablas (SQLite o Postgres)
print("Creando tablas en base de datos...")
Base.metadata.create_all(bind=engine)

# 2. Sesión
db = SessionLocal()

# 3. Datos de Prueba (Simulando lo que vendría de Zoho)
test_doc = "12345678"
existing_user = db.query(User).filter(User.numero_documento == test_doc).first()

if not existing_user:
    print(f"Creando usuario de prueba: {test_doc}")
    fake_user = User(
        zoho_id="z_99999",
        tipo_documento="CC",
        numero_documento=test_doc,
        nombres="Juan",
        primer_apellido="Perez",
        segundo_apellido="Test",
        fecha_nacimiento=date(1990, 5, 20),
        sexo_asignado="Masculino",
        departamento_residencia="Bogota D.C.",
        ciudad_residencia="Bogota",
        direccion="Calle Falsa 123",
        telefono="3001234567",
        correo="juan.test@example.com",
        edad=33,
        rango_edad="29-45",
        
        # Campos Zoho Caracterización
        jefe_hogar_zoho=True,
        tiene_sisben=True,
        grupo_sisben_a=None,
        grupo_sisben_b="B2", # Grupo B
        grupo_sisben_c=None,
        victima_trata=False,
        victima_violencia_genero=False,
        lgbti_zoho=False,
        discapacidad_zoho=False
    )
    db.add(fake_user)
    db.commit()
    print("Usuario creado exitosamente.")
else:
    print(f"El usuario {test_doc} ya existe.")

db.close()
print("Base de datos lista para pruebas.")
print("--> Usa el documento '12345678' en el login.")
