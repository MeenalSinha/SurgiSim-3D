# Deployment Guide

This document outlines the strategies and best practices for deploying SurgiSim-3D to a production environment.

## 🚀 Production Architecture

In a production setting, the architecture should be hardened for security and high availability.

```mermaid
graph LR
    User[Surgeon Workstation] -- HTTPS --> LB[Nginx / Load Balancer]
    LB -- Proxy --> FE[Frontend Container]
    LB -- Proxy / Auth --> BE[FastAPI Cluster]
    BE <--> Redis[(Session Cache)]
    BE <--> DB[(PostgreSQL)]
```

---

## 🐳 Docker Production Build

Use the provided `docker-compose.yml` as a baseline. For production, ensure you use the production-optimized Dockerfiles.

### Backend Optimization
The `backend/Dockerfile` should use a multi-stage build to keep images small and use `gunicorn` with `uvicorn` workers:

```dockerfile
# Start with standard uvicorn
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

### Frontend Optimization
The `frontend/Dockerfile` builds the Vite app and serves it via Nginx:

```bash
docker build -t surgisim-frontend ./frontend
```

---

## 🌐 Environment Variables

Ensure these are set in your production environment (CI/CD or `.env` file):

| Environment Variable | Production Required | Note |
| :--- | :--- | :--- |
| `NODE_ENV` | `production` | Optimizes React & Vite |
| `VITE_API_URL` | `https://api.surgisim.example.com` | Point to your LB/Gateway |
| `SECRET_KEY` | **YES** | Generate a high-entropy string |
| `CORS_ORIGINS` | Specific Domain | Only allow your production URL |
| `DB_PATH` | Persisted Volume | Ensure backup strategies are active |

---

## 🛡️ Hardening & Compliance

1.  **SSL/TLS**: Always serve over `https`. Terminate SSL at the Nginx or Load Balancer level.
2.  **Rate Limiting**: The built-in rate limiter is set to `60 req/min`. Adjust `RATE_LIMIT` env var if needed.
3.  **Audit Persistence**: In production, we recommend migrating from SQLite to **PostgreSQL** for better concurrency and ACID compliance.
4.  **Security Headers**: Configure Nginx to include `Content-Security-Policy`, `X-Frame-Options`, and `HSTS`.

---

## 📈 Monitoring

- **Health Checks**: Monitor `/v1/health` for uptime.
- **Log Aggregation**: All agents emit structured JSON logs. Pipe these to ELK (Elasticsearch, Logstash, Kibana) or Datadog for tracing session trajectories.
- **Agent Latency**: Track the time taken for `run_full_pipeline` to identify bottlenecks in risk analysis or explanation generation.

---

## 🔄 CI/CD Pipeline

We recommend a standard GitHub Actions workflow:
1.  **Lint**: `flake8` (Python), `eslint` (React).
2.  **Test**: `pytest` (Backend), `vitest` (Frontend).
3.  **Build**: Create Docker images.
4.  **Push**: Push to Amazon ECR / Google Artifact Registry.
5.  **Deploy**: Update K8s deployment or ECS service.
