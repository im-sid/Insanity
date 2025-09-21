"""
Firebase Configuration Module
Handles Firebase Admin SDK initialization and configuration
"""

import os
import json
from typing import Optional
import firebase_admin
from firebase_admin import credentials, auth
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class FirebaseConfig:
    """Firebase configuration and initialization"""
    
    _app: Optional[firebase_admin.App] = None
    _initialized: bool = False
    
    @classmethod
    def initialize(cls) -> firebase_admin.App:
        """Initialize Firebase Admin SDK"""
        if cls._initialized and cls._app:
            return cls._app
        
        try:
            # Try to use service account file path first
            service_account_path = os.getenv('FIREBASE_SERVICE_ACCOUNT_PATH')
            
            if service_account_path and os.path.exists(service_account_path):
                # Use service account file
                cred = credentials.Certificate(service_account_path)
                print(f"✅ Using Firebase service account file: {service_account_path}")
            else:
                # Use environment variables to create credentials
                service_account_info = {
                    "type": "service_account",
                    "project_id": os.getenv('FIREBASE_PROJECT_ID'),
                    "private_key_id": os.getenv('FIREBASE_PRIVATE_KEY_ID'),
                    "private_key": os.getenv('FIREBASE_PRIVATE_KEY', '').replace('\\n', '\n'),
                    "client_email": os.getenv('FIREBASE_CLIENT_EMAIL'),
                    "client_id": os.getenv('FIREBASE_CLIENT_ID'),
                    "auth_uri": os.getenv('FIREBASE_AUTH_URI'),
                    "token_uri": os.getenv('FIREBASE_TOKEN_URI'),
                    "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                    "universe_domain": "googleapis.com"
                }
                
                # Validate required fields
                required_fields = ['project_id', 'private_key', 'client_email']
                missing_fields = [field for field in required_fields if not service_account_info.get(field)]
                
                if missing_fields:
                    raise ValueError(f"Missing required Firebase configuration: {', '.join(missing_fields)}")
                
                cred = credentials.Certificate(service_account_info)
                print("✅ Using Firebase credentials from environment variables")
            
            # Initialize Firebase app
            cls._app = firebase_admin.initialize_app(cred)
            cls._initialized = True
            
            print(f"🔥 Firebase Admin SDK initialized successfully for project: {os.getenv('FIREBASE_PROJECT_ID')}")
            return cls._app
            
        except Exception as e:
            print(f"❌ Failed to initialize Firebase Admin SDK: {str(e)}")
            raise e
    
    @classmethod
    def get_app(cls) -> firebase_admin.App:
        """Get the Firebase app instance"""
        if not cls._initialized:
            return cls.initialize()
        return cls._app
    
    @classmethod
    def verify_id_token(cls, id_token: str) -> dict:
        """Verify Firebase ID token and return decoded token"""
        try:
            # Ensure Firebase is initialized
            cls.get_app()
            
            # Verify the ID token
            decoded_token = auth.verify_id_token(id_token)
            return decoded_token
            
        except auth.InvalidIdTokenError:
            raise ValueError("Invalid ID token")
        except auth.ExpiredIdTokenError:
            raise ValueError("Expired ID token")
        except Exception as e:
            raise ValueError(f"Token verification failed: {str(e)}")
    
    @classmethod
    def get_user(cls, uid: str) -> auth.UserRecord:
        """Get user record by UID"""
        try:
            cls.get_app()
            return auth.get_user(uid)
        except auth.UserNotFoundError:
            raise ValueError(f"User not found: {uid}")
        except Exception as e:
            raise ValueError(f"Failed to get user: {str(e)}")
    
    @classmethod
    def create_custom_token(cls, uid: str, additional_claims: Optional[dict] = None) -> str:
        """Create a custom token for a user"""
        try:
            cls.get_app()
            return auth.create_custom_token(uid, additional_claims)
        except Exception as e:
            raise ValueError(f"Failed to create custom token: {str(e)}")

# Initialize Firebase when module is imported
try:
    FirebaseConfig.initialize()
except Exception as e:
    print(f"⚠️  Firebase initialization deferred: {str(e)}")