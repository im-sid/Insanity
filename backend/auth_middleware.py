"""
Authentication Middleware for Flask
Handles Firebase token verification and route protection
"""

from functools import wraps
from flask import request, jsonify, g
from firebase_config import FirebaseConfig
import traceback

class AuthMiddleware:
    """Firebase authentication middleware for Flask"""
    
    @staticmethod
    def extract_token_from_request() -> str:
        """Extract Firebase ID token from request headers"""
        # Check Authorization header first
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            return auth_header.split('Bearer ')[1]
        
        # Check custom header
        token = request.headers.get('X-Firebase-Token')
        if token:
            return token
        
        # Check JSON body
        if request.is_json:
            data = request.get_json(silent=True)
            if data and 'firebase_token' in data:
                return data['firebase_token']
        
        return None
    
    @staticmethod
    def verify_firebase_token(token: str) -> dict:
        """Verify Firebase ID token and return user info"""
        try:
            if not token:
                raise ValueError("No token provided")
            
            # Verify token with Firebase
            decoded_token = FirebaseConfig.verify_id_token(token)
            
            return {
                'uid': decoded_token['uid'],
                'email': decoded_token.get('email'),
                'email_verified': decoded_token.get('email_verified', False),
                'name': decoded_token.get('name'),
                'picture': decoded_token.get('picture'),
                'firebase_claims': decoded_token
            }
            
        except Exception as e:
            print(f"Token verification failed: {str(e)}")
            raise ValueError(f"Invalid token: {str(e)}")
    
    @staticmethod
    def require_auth(f):
        """Decorator to require authentication for Flask routes"""
        @wraps(f)
        def decorated_function(*args, **kwargs):
            try:
                # Extract token from request
                token = AuthMiddleware.extract_token_from_request()
                
                if not token:
                    return jsonify({
                        'error': True,
                        'error_code': 'NO_TOKEN',
                        'message': 'Authentication token required'
                    }), 401
                
                # Verify token
                user_info = AuthMiddleware.verify_firebase_token(token)
                
                # Store user info in Flask's g object for use in route
                g.current_user = user_info
                g.user_id = user_info['uid']
                
                return f(*args, **kwargs)
                
            except ValueError as e:
                return jsonify({
                    'error': True,
                    'error_code': 'INVALID_TOKEN',
                    'message': str(e)
                }), 401
            except Exception as e:
                print(f"Authentication error: {str(e)}")
                print(f"Traceback: {traceback.format_exc()}")
                return jsonify({
                    'error': True,
                    'error_code': 'AUTH_ERROR',
                    'message': 'Authentication failed'
                }), 500
        
        return decorated_function
    
    @staticmethod
    def optional_auth(f):
        """Decorator for optional authentication (doesn't fail if no token)"""
        @wraps(f)
        def decorated_function(*args, **kwargs):
            try:
                # Extract token from request
                token = AuthMiddleware.extract_token_from_request()
                
                if token:
                    try:
                        # Verify token if present
                        user_info = AuthMiddleware.verify_firebase_token(token)
                        g.current_user = user_info
                        g.user_id = user_info['uid']
                    except Exception as e:
                        print(f"Optional auth failed: {str(e)}")
                        g.current_user = None
                        g.user_id = None
                else:
                    g.current_user = None
                    g.user_id = None
                
                return f(*args, **kwargs)
                
            except Exception as e:
                print(f"Optional authentication error: {str(e)}")
                g.current_user = None
                g.user_id = None
                return f(*args, **kwargs)
        
        return decorated_function
    
    @staticmethod
    def get_current_user():
        """Get current authenticated user from Flask g object"""
        return getattr(g, 'current_user', None)
    
    @staticmethod
    def get_current_user_id():
        """Get current authenticated user ID from Flask g object"""
        return getattr(g, 'user_id', None)
    
    @staticmethod
    def handle_auth_error(error_code: str, message: str, status_code: int = 401):
        """Standard error response for authentication failures"""
        return jsonify({
            'error': True,
            'error_code': error_code,
            'message': message,
            'timestamp': FirebaseConfig.get_app().project_id if FirebaseConfig._initialized else None
        }), status_code

# Convenience functions for use in routes
def require_auth(f):
    """Convenience function for requiring authentication"""
    return AuthMiddleware.require_auth(f)

def optional_auth(f):
    """Convenience function for optional authentication"""
    return AuthMiddleware.optional_auth(f)

def get_current_user():
    """Get current authenticated user"""
    return AuthMiddleware.get_current_user()

def get_current_user_id():
    """Get current authenticated user ID"""
    return AuthMiddleware.get_current_user_id()