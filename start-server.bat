@echo off
echo ========================================
echo 🚀 5-Agent Requirements Processing System
echo ========================================
echo.
echo Starting server with both frontend and backend...
echo.
cd backend
echo Server will be available at:
echo 📄 Main App: http://localhost:5000/
echo 🔐 Auth Page: http://localhost:5000/auth.html
echo 🐛 Debug Page: http://localhost:5000/debug.html
echo 🔌 API Endpoints: http://localhost:5000/api/*
echo.
python server.py
pause