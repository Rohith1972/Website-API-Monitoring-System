# MonitorPulse — Website & API Monitoring SaaS

MonitorPulse is a production-oriented SaaS platform for automated website uptime checks, REST API endpoint validation, SSL certificate monitoring, incident tracking, multi-channel alerting, analytics dashboards, and AI-powered incident analysis.

## Tech Stack

- **Frontend:** React (JavaScript), Vite, Tailwind CSS, React Router, Axios, Lucide React *(Recharts, React Hook Form, Zod added in upcoming phases)*
- **Backend:** Python 3.11/3.12, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2.x (`pymysql`), Alembic, HTTPX
- **Background Processing:** Celery, Celery Beat, Redis 7
- **Database:** MySQL 8.0
- **Infrastructure:** Docker & Docker Compose

## Services (Docker Compose)

| Service | Purpose | Port |
| :--- | :--- | :--- |
| `mysql` | Primary relational database (`utf8mb4`, UTC) | `3306` |
| `redis` | Celery message broker, result backend, locks | `6379` |
| `backend` | FastAPI REST API + OpenAPI docs (`/docs`) | `8000` |
| `celery_worker_monitoring` | Executes scheduled & manual HTTP checks | — |
| `celery_worker_aux` | Executes notifications, SSL checks, AI analysis | — |
| `celery_beat` | Single database-driven scheduler coordinator | — |
| `frontend` | React + Vite web application | `5173` |

## Quick Start (Docker Compose)

```bash
cp .env.example .env
# Edit .env with strong passwords and secrets
docker compose up --build
```

Verify health endpoints:
- Frontend: `http://localhost:5173`
- API Liveness: `http://localhost:8000/api/v1/health`
- API Readiness (MySQL + Redis): `http://localhost:8000/api/v1/health/ready`
- Swagger Docs: `http://localhost:8000/docs`

## Local Development Without Docker

### Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
pytest
```

### Frontend
```bash
cd frontend
npm install
npm run dev
npm test
npm run build
```

## Development Phases

- [x] **Phase 1:** System Architecture & Database Design
- [x] **Phase 2:** Project Setup, Docker Compose & Health Checks
- [ ] **Phase 3:** Database Models, Alembic Migrations & JWT Authentication
- [ ] **Phase 4:** Website & API Monitor CRUD (Encrypted Secrets)
- [ ] **Phase 5:** SSRF-Safe HTTPX Monitoring Engine
- [ ] **Phase 6:** Celery Beat Scheduler & Redis Workers
- [ ] **Phase 7:** Incident Lifecycle & Recovery Tracking
- [ ] **Phase 8:** Multi-Channel Notifications & Deduplication
- [ ] **Phase 9:** SSL Certificate Monitoring
- [ ] **Phase 10:** Analytics APIs & SaaS Dashboard
- [ ] **Phase 11:** AI-Powered Incident Analysis
- [ ] **Phase 12:** CSV & PDF Reports
- [ ] **Phase 13:** Integration & Security Testing
- [ ] **Phase 14:** Production Deployment
