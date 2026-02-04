from sqlalchemy import Column, Integer, String, DateTime, Text, JSON, Date, Boolean, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base

class User(Base):
    __tablename__ = "users"

    # --- Identificadores ---
    id = Column(Integer, primary_key=True, index=True)
    zoho_id = Column(String, unique=True, index=True, nullable=True)
    
    # --- FASE 1: 26 Campos de Zoho CRM ---
    tipo_documento = Column(String, nullable=True)
    numero_documento = Column(String, unique=True, index=True)
    nombres = Column(String, nullable=True)
    primer_apellido = Column(String, nullable=True)
    segundo_apellido = Column(String, nullable=True)
    fecha_nacimiento = Column(Date, nullable=True)
    fecha_expedicion = Column(Date, nullable=True)
    sexo_asignado = Column(String, nullable=True)
    departamento_residencia = Column(String, nullable=True)
    ciudad_residencia = Column(String, nullable=True)
    direccion = Column(String, nullable=True)
    telefono = Column(String, nullable=True)
    correo = Column(String, nullable=True)
    edad = Column(Integer, nullable=True)
    rango_edad = Column(String, nullable=True)
    localidad_residencia = Column(String, nullable=True)
    
    # Campos de Caracterización Zoho (pre-existentes)
    auto_reconocimiento_etnico = Column(String, nullable=True) # "De acuerdo con su cultura..."
    jefe_hogar_zoho = Column(Boolean, nullable=True)
    discapacidad_zoho = Column(Boolean, nullable=True)
    lgbti_zoho = Column(Boolean, nullable=True)
    tiene_sisben = Column(Boolean, nullable=True)
    grupo_sisben_a = Column(String, nullable=True)
    grupo_sisben_b = Column(String, nullable=True)
    grupo_sisben_c = Column(String, nullable=True)
    victima_trata = Column(Boolean, nullable=True)
    victima_violencia_genero = Column(Boolean, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # --- Relaciones ---
    vrd_data = relationship("VRDData", back_populates="user", uselist=False, cascade="all, delete-orphan")
    interactions = relationship("Interaction", back_populates="user")

class VRDData(Base):
    """
    Almacena las respuestas de la Encuesta VRD y los resultados del Motor Lógico.
    """
    __tablename__ = "vrd_data"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    
    # --- FASE 2: Respuestas Encuesta (JSONB) ---
    # Almacenamos las respuestas de las secciones B, C, D, E, F, G en un JSON
    # para flexibilidad si las preguntas cambian. 
    # Claves esperadas: "b_etnia", "c_comunicacion", etc.
    survey_responses = Column(JSON, default={}) 

    # --- FASE 3: Asignación (Resultados Motor Lógico) ---
    ruta_psicosocial = Column(String, nullable=True) # Nodo 1
    justificacion_psicosocial = Column(Text, nullable=True)

    ruta_tecnica = Column(String, nullable=True)     # Nodo 2
    justificacion_tecnica = Column(Text, nullable=True)

    ruta_blanda = Column(String, nullable=True)      # Nodo 3
    justificacion_blanda = Column(Text, nullable=True)

    ruta_barreras = Column(String, nullable=True)    # Nodo 4
    justificacion_barreras = Column(Text, nullable=True)

    user = relationship("User", back_populates="vrd_data")

class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    interaction_type = Column(String) # 'voice', 'text', 'form_submission'
    
    transcript = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)
    audio_file_path = Column(String, nullable=True)
    
    user = relationship("User", back_populates="interactions")
