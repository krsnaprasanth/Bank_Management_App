import os
import secrets

class Config:
    # Flask Secret Key for session management
    SECRET_KEY = os.environ.get('FLASK_SECRET_KEY') or secrets.token_hex(32) # Use a strong key for production

    