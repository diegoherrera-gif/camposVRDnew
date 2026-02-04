#!/bin/bash
set -e

# Actualizar sistema
sudo apt update && sudo apt upgrade -y

# Instalar dependencias del sistema
sudo apt install -y python3-pip python3-venv nginx postgresql postgresql-contrib ffmpeg

# Configurar PostgreSQL (Básico - Ajustar seguridad en prod)
sudo -u postgres psql -c "CREATE USER voicebot_user WITH PASSWORD 'secure_password';"
sudo -u postgres psql -c "CREATE DATABASE voicebot_db OWNER voicebot_user;"

# Crear entorno virtual
python3 -m venv venv
source venv/bin/activate

# Instalar dependencias de Python
pip install fastapi uvicorn sqlalchemy psycopg2-binary requests gspread oauth2client python-dotenv openai

# Configurar Nginx
sudo cp deploy/nginx.conf /etc/nginx/sites-available/voicebot
sudo ln -s /etc/nginx/sites-available/voicebot /etc/nginx/sites-enabled/
sudo rm /etc/nginx/sites-enabled/default
sudo systemctl restart nginx

echo "Instalación completada. Ejecuta 'uvicorn main:app --host 0.0.0.0 --port 8000' para probar."
