@echo off
echo SurgiSim-3D - Starting...
echo.

echo Starting FastAPI backend on http://localhost:8000...
cd backend
if not exist venv (
  python -m venv venv
)
call venv\Scripts\activate
pip install -r requirements.txt -q
start "SurgiSim Backend" cmd /k "python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000"
cd ..

timeout /t 3 /nobreak >nul

echo Starting React frontend on http://localhost:5173...
cd frontend
if not exist node_modules (
  npm install
)
start "SurgiSim Frontend" cmd /k "npm run dev"
cd ..

echo.
echo SurgiSim-3D is running:
echo   Frontend: http://localhost:5173
echo   Backend:  http://localhost:8000
echo   API Docs: http://localhost:8000/docs
echo.
pause
