# Setup and Installation

This guide provides step-by-step instructions to get SurgiSim-3D running on your local machine for development and testing.

## 📋 Prerequisites

Ensure you have the following installed:
- **Python 3.11** (Recommended for stable dependency wheels)
- **Node.js 18+**
- **npm** or **yarn**
- **Docker & Docker Compose** (Optional, for containerized setup)

---

## 🐳 Containerized Setup (Quickest)

The easiest way to run the full stack is using Docker:

```bash
# Clone the repository
git clone https://github.com/your-repo/surgisim-3d.git
cd surgisim-3d

# Start all services
docker-compose up --build
```

The system will be available at:
- **Frontend**: http://localhost
- **Backend**: http://localhost:8000
- **Documentation**: http://localhost:8000/docs

---

## 💻 Manual Setup (Development)

### 1. Backend Setup (FastAPI)

```bash
cd backend

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\\Scripts\\activate

# Install dependencies
pip install -r requirements.txt

# Start the server (runs on port 8000 by default)
python -m uvicorn main:app --reload --port 8000
```

### 2. Frontend Setup (Vite + React)

Open a new terminal session:

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

The frontend will start on http://localhost:5173.

---

## ⚙️ Configuration

SurgiSim-3D uses environment variables for configuration. Create a `.env` file in the `backend` directory based on `.env.example`:

| Variable | Description | Default |
| :--- | :--- | :--- |
| `DB_PATH` | Path to SQLite database file | `surgisim.db` |
| `CORS_ORIGINS` | Allowed origins for CORS | `http://localhost:5173` |
| `SECRET_KEY` | Key for JWT signing | `CHANGEME_PRODUCTION_ONLY` |
| `RATE_LIMIT` | Requests per minute on /simulate | `60` |

---

## 🧪 Verifying the Installation

1.  **Backend Health**: Visit http://localhost:8000/v1/health. You should receive a `"status": "healthy"` response.
2.  **3D Rendering**: Open the frontend. You should see a 3D Liver model loading in the center viewport.
3.  **Agent Logic**: Click on the organ surface. The "Agent Pipeline" bar should animate, and a risk score should appear on the right.

---

## 🛠️ Troubleshooting

- **ModuleNotFoundError**: Ensure your virtual environment is activated. If `pydantic-core` fail to build, use **Python 3.11** which has pre-built wheels.
- **3D Model not loading**: Check the browser console. This is usually due to the backend being unreachable. In manual dev mode, both should be on `localhost`.
- **SQLite Locked**: If the database is busy, ensure only one instance of the backend is running.
