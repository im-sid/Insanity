# Backend - 5-Agent Requirements Processing API

This directory contains the backend Flask API server for the 5-Agent Requirements Processing system.

## Files

- `server.py` - Main Flask application with API endpoints
- `firebase_config.py` - Firebase authentication configuration
- `user_manager.py` - User management and database operations
- `auth_middleware.py` - Authentication middleware for protected routes
- `requirements.txt` - Python dependencies
- `.env` - Environment variables (API keys, database config)
- `shrinko-54d3e-firebase-adminsdk-fbsvc-d5b9121a40.json` - Firebase service account key

## API Endpoints

### Authentication
- `POST /api/register` - User registration
- `POST /api/login` - User login
- `POST /api/logout` - User logout

### Requirements Processing
- `POST /api/submit` - Submit requirements for 5-agent processing
- `POST /api/extend` - Extend existing requirements with additional context
- `GET /api/history` - Get user's processing history
- `DELETE /api/history/<run_id>` - Delete specific processing run

### Enhanced Validation
The system supports multiple validation modes:
- **Moderate** - Balanced validation with reasonable feasibility checks
- **Strict** - Rigorous validation with strict feasibility requirements  
- **Lenient** - Permissive validation allowing creative/speculative requirements

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Configure environment variables in `.env`:
```
OPENAI_API_KEY=your_openai_api_key
FIREBASE_PROJECT_ID=shrinko-54d3e
DATABASE_URL=your_database_url
```

3. Run the server:
```bash
python server.py
```

The server will start on `http://localhost:5000`

## Features

### 5-Agent Processing Pipeline
1. **Problem Analysis** - Analyzes problem scope and context
2. **Stakeholder Analysis** - Identifies stakeholders and use cases
3. **Requirements Extraction** - Extracts functional requirements
4. **Requirements Refinement** - Refines and organizes requirements
5. **Enhanced Validation** - Multi-component validation with:
   - Reality Validator (physical/biological impossibilities)
   - Feasibility Analyzer (technical feasibility)
   - Conflict Detector (requirement contradictions)
   - Timeline Assessor (realistic timelines)

### Authentication
- Firebase Authentication integration
- JWT token-based session management
- Protected API endpoints
- User-specific data isolation

### Database
- User management with Firebase
- Processing history storage
- Run tracking and retrieval