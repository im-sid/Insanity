# 🤖 5-Agent Requirements Processing System

An advanced AI-powered system that transforms problem statements into structured software requirements using a 5-agent processing pipeline with enhanced PDF formatting capabilities.

## 🏗️ Project Structure

```
├── frontend/           # Web application frontend
│   ├── index.html     # Main application with enhanced PDF formatting
│   ├── auth.html      # Authentication interface
│   └── README.md      # Frontend documentation
├── backend/           # Flask API server
│   ├── server.py      # Main Flask application
│   ├── firebase_config.py
│   ├── user_manager.py
│   ├── auth_middleware.py
│   ├── requirements.txt
│   ├── .env
│   └── README.md      # Backend documentation
├── .kiro/             # Kiro IDE specifications
│   └── specs/         # Feature specifications
└── README.md          # This file
```

## ✨ Key Features

### 🔄 5-Agent Processing Pipeline
1. **Problem Analysis Agent** - Analyzes scope, context, and challenges
2. **Stakeholder & Use Case Agent** - Identifies stakeholders and use cases
3. **Requirements Extraction Agent** - Extracts functional requirements
4. **Requirements Refinement Agent** - Refines and organizes requirements
5. **Enhanced Validation Agent** - Multi-component validation with intelligent scoring

### 📄 Enhanced PDF Formatting
- **Markdown Support**: Renders `**bold**`, `*italic*`, `` `code` `` formatting
- **Headers**: Supports `# ## ###` with appropriate font sizing
- **Lists**: Bullet points and numbered lists with proper indentation
- **Code Blocks**: Monospace font with background styling
- **Error Handling**: Graceful fallback to plain text

### 🎯 Validation Modes
- **Moderate** - Balanced validation (recommended)
- **Strict** - Rigorous feasibility checking
- **Lenient** - Creative and speculative requirements allowed

### 🔐 Authentication
- Firebase Authentication integration
- User-specific processing history
- Secure API endpoints

## 🚀 Quick Start

### Backend Setup
```bash
cd backend
pip install -r requirements.txt
python server.py
```

### Frontend Setup
1. Open `frontend/index.html` in a web browser
2. Or serve with a local web server:
```bash
cd frontend
python -m http.server 8000
```

## 📊 Usage

1. **Enter Problem Statement**: Describe your requirements or problem
2. **Select Validation Mode**: Choose appropriate validation level
3. **Process**: Click "Process with 5 AI Agents"
4. **Review Results**: View structured requirements from each agent
5. **Download PDF**: Export formatted PDF with proper markdown rendering

## 🧪 Testing PDF Formatting

Add `?test=true` to the URL to enable PDF formatting tests:
```
http://localhost:8000/index.html?test=true
```

## 📝 Example Input

```
Users are complaining that our login process takes too long. We need to support both Google SSO and traditional email login. The system must be secure and fast. Password reset should be simple and user-friendly. We expect about 5000 daily active users.
```

## 🔧 Configuration

### Environment Variables (backend/.env)
```
OPENAI_API_KEY=your_openai_api_key
FIREBASE_PROJECT_ID=shrinko-54d3e
DATABASE_URL=your_database_url
```

### Firebase Configuration
Update Firebase config in `frontend/index.html` and `backend/firebase_config.py`

## 📋 Recent Improvements

### PDF Formatting Enhancement
- ✅ Markdown parser for bold, italic, code formatting
- ✅ Header rendering with proper font sizes
- ✅ List formatting with bullets and indentation
- ✅ Code block styling with background
- ✅ Comprehensive error handling and fallbacks
- ✅ Test suite for validation

### Enhanced Validation System
- ✅ Multi-component validation (Reality, Feasibility, Conflicts, Timeline)
- ✅ Intelligent success rate scoring
- ✅ Validation mode selection
- ✅ Improved requirement feasibility assessment

## 🤝 Contributing

1. Check `.kiro/specs/` for feature specifications
2. Follow the established project structure
3. Test PDF formatting with various markdown combinations
4. Ensure backward compatibility

## 📄 License

This project is part of a requirements processing system with AI agent integration.