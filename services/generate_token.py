import requests

# CONFIGURACIÓN
CLIENT_ID = "1000.CWUSLQZEBYI6TR45DC74G3V12HQSCP"
CLIENT_SECRET = "8ee7f4b42477dd8c68ed17281974f0ea7709c087a2"
AUTH_CODE = "1000.66669049c7e9a8a7ce1904f10b399ed5.4ddba6f29c87e99e327fbfcaf2d06ece"
REDIRECT_URI = "https://www.google.com" # Asumiendo que esta fue la usada al generar el código en Self Client (Self Client usa esta por defecto a veces, o v2)

def generate_tokens():
    url = "https://accounts.zoho.com/oauth/v2/token"
    params = {
        "grant_type": "authorization_code",
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "redirect_uri": REDIRECT_URI,
        "code": AUTH_CODE
    }
    
    print(f"Solicitando token a Zoho...")
    try:
        response = requests.post(url, data=params)
        data = response.json()
        
        if "refresh_token" in data:
            print("\n¡ÉXITO! Aquí están tus credenciales:")
            print("-" * 50)
            print(f"ZOHO_CLIENT_ID={CLIENT_ID}")
            print(f"ZOHO_CLIENT_SECRET={CLIENT_SECRET}")
            print(f"ZOHO_REFRESH_TOKEN={data['refresh_token']}")
            print("-" * 50)
            
            # Guardar automáticamente en .env
            with open(".env", "w") as f:
                f.write(f"ZOHO_CLIENT_ID={CLIENT_ID}\n")
                f.write(f"ZOHO_CLIENT_SECRET={CLIENT_SECRET}\n")
                f.write(f"ZOHO_REFRESH_TOKEN={data['refresh_token']}\n")
            print("Guardado automáticamente en .env")
            
        else:
            print("\nERROR al generar token:")
            print(data)
            
    except Exception as e:
        print(f"Excepción: {e}")

if __name__ == "__main__":
    generate_tokens()
