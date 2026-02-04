import requests
import os
import time

class ZohoOAuthService:
    def __init__(self):
        self.client_id = os.getenv("ZOHO_CLIENT_ID")
        self.client_secret = os.getenv("ZOHO_CLIENT_SECRET")
        self.refresh_token = os.getenv("ZOHO_REFRESH_TOKEN")
        self.access_token = None
        self.token_expiry = 0

    def get_valid_token(self):
        """Retorna un access token válido, renovándolo si es necesario."""
        if self.access_token and time.time() < self.token_expiry:
            return self.access_token
        
        return self.refresh_access_token()

    def refresh_access_token(self):
        """Renueva el access token usando el refresh token."""
        url = "https://accounts.zoho.com/oauth/v2/token"
        params = {
            "refresh_token": self.refresh_token,
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "grant_type": "refresh_token"
        }
        
        try:
            response = requests.post(url, params=params)
            data = response.json()
            
            if "access_token" in data:
                self.access_token = data["access_token"]
                # Expires in seconds from now (usually 3600), subtract a buffer
                expires_in = data.get("expires_in_sec", 3600)
                self.token_expiry = time.time() + expires_in - 60 
                return self.access_token
            else:
                print(f"Error refrescando token Zoho: {data}")
                return None
        except Exception as e:
            print(f"Excepción al refrescar token Zoho: {e}")
            return None
