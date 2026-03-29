#!/usr/bin/env bash
# Start backend and frontend together

echo "SurgiSim-3D - Starting..."
echo ""

# Check Python
if ! command -v python3 &>/dev/null; then
  echo "ERROR: Python 3 not found. Please install Python 3.11+"
  exit 1
fi

# Check Node
if ! command -v node &>/dev/null; then
  echo "ERROR: Node.js not found. Please install Node.js 18+"
  exit 1
fi

# Start backend
echo "Starting FastAPI backend on http://localhost:8000..."
cd backend

if [ ! -d "venv" ]; then
  echo "  Creating virtual environment..."
  python3 -m venv venv
fi

source venv/bin/activate
pip install -r requirements.txt -q

python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
echo "  Backend PID: $BACKEND_PID"
cd ..

# Wait for backend to start
sleep 2

# Start frontend
echo ""
echo "Starting React frontend on http://localhost:5173..."
cd frontend

if [ ! -d "node_modules" ]; then
  echo "  Installing npm packages..."
  npm install
fi

npm run dev &
FRONTEND_PID=$!
echo "  Frontend PID: $FRONTEND_PID"
cd ..

echo ""
echo "SurgiSim-3D is running:"
echo "  Frontend: http://localhost:5173"
echo "  Backend:  http://localhost:8000"
echo "  API Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop all processes."

# Cleanup on exit
trap "echo 'Shutting down...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" INT TERM

wait
