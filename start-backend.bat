@echo off
echo Starting 5-Agent Requirements Processing Server...
echo This will serve both the backend API and frontend on the same port
echo.
cd backend
python server.py
pause