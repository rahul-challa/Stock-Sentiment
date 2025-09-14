@echo off
echo Starting Stock Risk Monitor...
echo.

REM Start the FastAPI backend
echo Starting API backend...
start "API Backend" cmd /k "python -m uvicorn app.main:app --host 0.0.0.0 --port 8000"

REM Wait a moment for backend to start
timeout /t 3 /nobreak >nul

REM Start the Streamlit frontend
echo Starting Streamlit frontend...
start "Streamlit Frontend" cmd /k "python -m streamlit run ui/app.py --server.port 8501 --server.address 0.0.0.0"

echo.
echo ✅ Both services are starting up!
echo 📊 Frontend: http://localhost:8501
echo 🔧 API: http://localhost:8000
echo 📚 API Docs: http://localhost:8000/docs
echo.
echo Press any key to exit this window...
pause >nul
