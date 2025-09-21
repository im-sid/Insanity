# Firebase Authentication Design Document

## Overview

This design document outlines the integration of Firebase Authentication into the existing 5-Agent Requirements Processing Flask application. The solution will provide secure user authentication using email/password and Google Sign-In, while maintaining the current application functionality and user experience.

The authentication system will be implemented as a middleware layer that protects the existing API endpoints and associates user processing sessions with authenticated user accounts. The frontend will be enhanced with a modern authentication interface that appears before the main application.

## Architecture

### High-Level Architecture

```mermaid
graph TB
    A[User Browser] --> B[Authentication Layer]
    B --> C[Flask Application]
    C --> D[Firebase Admin SDK]
    C --> E[Existing 5-Agent Pipeline]
    D --> F[Firebase Authentication]
    F --> G[Firebase Project]
    
    subgraph "Frontend Components"
        H[Login/Register UI]
        I[Main Application UI]
        J[Authentication State Manager]
    end
    
    subgraph "Backend Components"
        K[Auth Middleware]
        L[User Session Manager]
        M[Protected API Routes]
    end
    
    A --> H
    H --> I
    J --> K
    K --> L
    L --> M
    M --> E
```

### Authentication Flow

```mermaid
sequenceDiagram
    participant U as User
    participant F as Frontend
    participant B as Flask Backend
    participant FA as Firebase Auth
    
    U->>F: Access Application
    F->>F: Check Auth State
    alt Not Authenticated
        F->>U: Show Login/Register
        U->>F: Submit Credentials
        F->>FA: Authenticate User
        FA->>F: Return ID Token
        F->>B: Send Request with Token
        B->>FA: Verify Token
        FA->>B: Return User Info
        B->>F: Return Success + User Data
        F->>U: Show Main Application
    else Already Authenticated
        F->>U: Show Main Application
    end
```

## Components and Interfaces

### 1. Frontend Authentication Components

#### AuthenticationManager (JavaScript)
- **Purpose**: Manages Firebase client-side authentication state
- **Key Methods**:
  - `initializeAuth()`: Initialize Firebase client SDK
  - `signInWithEmail(email, password)`: Email/password authentication
  - `signUpWithEmail(email, password)`: User registration
  - `signInWithGoogle()`: Google OAuth authentication
  - `signOut()`: User logout
  - `onAuthStateChanged(callback)`: Listen for auth state changes
  - `getCurrentUser()`: Get current authenticated user
  - `getIdToken()`: Get Firebase ID token for API requests

#### LoginRegisterUI (HTML/CSS/JavaScript)
- **Purpose**: Provides authentication interface
- **Features**:
  - Tabbed interface for Login/Register
  - Email/password form validation
  - Google Sign-In button
  - Password reset functionality
  - Responsive design matching existing UI theme
  - Loading states and error handling

### 2. Backend Authentication Components

#### AuthMiddleware (Python Flask)
- **Purpose**: Validates Firebase tokens on API requests
- **Key Functions**:
  - `verify_firebase_token(token)`: Verify Firebase ID token
  - `require_auth(f)`: Decorator for protected routes
  - `get_current_user()`: Extract user info from token
  - `handle_auth_error()`: Handle authentication errors

#### UserSessionManager (Python)
- **Purpose**: Manages user-specific data and sessions
- **Key Functions**:
  - `associate_run_with_user(run_id, user_id)`: Link processing runs to users
  - `get_user_runs(user_id)`: Retrieve user's processing history
  - `create_user_profile(user_info)`: Create user profile on first login
  - `update_user_activity(user_id)`: Track user activity

### 3. Database Schema Extensions

#### User-Run Association
```python
# Enhanced DB structure
DB_SCHEMA = {
    "runs": {
        "run_id": {
            "id": "string",
            "user_id": "string",  # NEW: Firebase UID
            "created_at": "timestamp",
            "input": "string",
            "business_objectives": "string",
            "history": "array",
            "final": "object",
            "status": "string",
            "is_public": "boolean"  # NEW: For sharing functionality
        }
    },
    "users": {  # NEW: User profiles
        "user_id": {
            "uid": "string",
            "email": "string",
            "display_name": "string",
            "photo_url": "string",
            "created_at": "timestamp",
            "last_login": "timestamp",
            "preferences": "object"
        }
    }
}
```

## Data Models

### User Model
```python
@dataclass
class User:
    uid: str
    email: str
    display_name: Optional[str]
    photo_url: Optional[str]
    created_at: datetime
    last_login: datetime
    preferences: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
    
    @classmethod
    def from_firebase_user(cls, firebase_user) -> 'User':
        return cls(
            uid=firebase_user.uid,
            email=firebase_user.email,
            display_name=firebase_user.display_name,
            photo_url=firebase_user.photo_url,
            created_at=datetime.utcnow(),
            last_login=datetime.utcnow(),
            preferences={}
        )
```

### Enhanced Run Model
```python
@dataclass
class ProcessingRun:
    id: str
    user_id: str  # NEW: Firebase UID
    created_at: datetime
    input: str
    business_objectives: str
    history: List[Dict[str, Any]]
    final: Optional[Dict[str, Any]]
    status: str
    is_public: bool = False  # NEW: For sharing
    
    def is_owned_by(self, user_id: str) -> bool:
        return self.user_id == user_id
```

## Error Handling

### Authentication Errors
- **Invalid Credentials**: Clear error message with password reset option
- **Network Errors**: Retry mechanism with user feedback
- **Token Expiration**: Automatic token refresh or re-authentication
- **Rate Limiting**: Progressive delays for failed attempts
- **Firebase Service Errors**: Graceful fallback with user notification

### Error Response Format
```python
{
    "error": True,
    "error_code": "AUTH_FAILED",
    "message": "Authentication failed. Please check your credentials.",
    "details": "Invalid email or password",
    "retry_after": 30  # For rate limiting
}
```

## Testing Strategy

### Unit Tests
- **AuthMiddleware**: Token validation, error handling
- **UserSessionManager**: User data operations, run associations
- **AuthenticationManager**: Client-side auth state management

### Integration Tests
- **End-to-End Authentication Flow**: Registration → Login → API Access → Logout
- **Google Sign-In Flow**: OAuth integration testing
- **Session Persistence**: Cross-browser session management
- **API Protection**: Verify all endpoints require authentication

### Security Tests
- **Token Validation**: Invalid/expired token handling
- **CSRF Protection**: Cross-site request forgery prevention
- **Rate Limiting**: Brute force attack prevention
- **Data Isolation**: Ensure users only access their own data

## Configuration Requirements

### Firebase Project Setup
```javascript
// Firebase configuration
const firebaseConfig = {
    apiKey: "your-api-key",
    authDomain: "your-project.firebaseapp.com",
    projectId: "your-project-id",
    storageBucket: "your-project.appspot.com",
    messagingSenderId: "123456789",
    appId: "your-app-id"
};
```

### Environment Variables
```bash
# .env additions
FIREBASE_PROJECT_ID=your-project-id
FIREBASE_PRIVATE_KEY_ID=your-private-key-id
FIREBASE_PRIVATE_KEY="-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n"
FIREBASE_CLIENT_EMAIL=firebase-adminsdk-xxx@your-project.iam.gserviceaccount.com
FIREBASE_CLIENT_ID=123456789
FIREBASE_AUTH_URI=https://accounts.google.com/o/oauth2/auth
FIREBASE_TOKEN_URI=https://oauth2.googleapis.com/token
```

### Required Dependencies
```txt
# Python dependencies
firebase-admin>=6.0.0
PyJWT>=2.4.0
cryptography>=3.4.8
requests>=2.28.0

# JavaScript dependencies (CDN)
firebase/app
firebase/auth
```

## Security Considerations

### Token Management
- Use Firebase ID tokens for API authentication
- Implement automatic token refresh
- Store tokens securely (httpOnly cookies or secure localStorage)
- Set appropriate token expiration times

### API Security
- Validate Firebase tokens on every protected request
- Implement rate limiting per user
- Use HTTPS for all authentication endpoints
- Sanitize all user inputs

### Data Privacy
- Store minimal user information
- Implement data retention policies
- Provide user data export/deletion capabilities
- Comply with GDPR requirements

## Performance Considerations

### Client-Side Optimization
- Lazy load Firebase SDK
- Cache authentication state
- Minimize token refresh requests
- Optimize bundle size

### Server-Side Optimization
- Cache Firebase public keys for token verification
- Implement connection pooling for Firebase Admin SDK
- Use async/await for Firebase operations
- Monitor authentication endpoint performance

## Migration Strategy

### Phase 1: Setup and Basic Authentication
1. Set up Firebase project and configuration
2. Implement basic email/password authentication
3. Add authentication middleware to Flask
4. Create user registration/login UI

### Phase 2: Google Sign-In and Enhanced Features
1. Implement Google OAuth integration
2. Add user profile management
3. Associate existing processing runs with users
4. Implement session management

### Phase 3: Advanced Features and Security
1. Add password reset functionality
2. Implement rate limiting and security measures
3. Add user preferences and settings
4. Optimize performance and add monitoring

### Backward Compatibility
- Existing processing runs will be migrated to a default "anonymous" user
- API endpoints will maintain existing functionality for authenticated users
- Current UI will be preserved within the authenticated application area