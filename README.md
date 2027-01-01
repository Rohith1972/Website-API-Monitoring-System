# MonitorPulse — Website & API Monitoring SaaS

MonitorPulse is a full-stack, production-oriented SaaS platform for automated website uptime checks, REST API endpoint validation, SSL/TLS certificate monitoring, incident tracking, multi-channel alerting, analytics dashboards, CSV/PDF reports, and optional AI-powered incident analysis.

## Tech Stack

- **Frontend:** React 18 (JavaScript), Vite 6, Tailwind CSS, React Router, Axios, Recharts, React Hook Form, Zod, Lucide React
- **Backend:** Python 3.11/3.12, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2.x (`pymysql`), Alembic, HTTPX, Argon2id, PyJWT, Fernet Encryption, ReportLab
- **Background Processing:** Celery, Celery Beat (single coordinator), Redis 7
- **Database:** MySQL 8.0 (`utf8mb4`, UTC)
- **DevOps:** Docker, Docker Compose (dev + production), Nginx SPA reverse proxy

## Key Security Highlights

- **SSRF Protection:** Blocks loopback, private, link-local/cloud metadata (`169.254.169.254`), CGNAT, multicast, reserved, and IPv4-mapped IPv6 targets; pins resolved IP per request while preserving `Host`/SNI; re-validates every redirect hop; strips `Authorization` on cross-origin redirects.
- **Secrets at Rest:** Monitor Bearer tokens, custom headers, request bodies, Telegram bot tokens, Discord webhooks, and generic webhook URLs/secrets are encrypted using Fernet (`ENCRYPTION_KEY`) and never returned in API responses or logs.
- **Authentication:** Argon2id password hashing, short-lived JWT access tokens, SHA-256 hashed rotating `HttpOnly` refresh tokens with family reuse detection, password reset tokens, and RBAC (`USER` / `ADMIN`).
- **Tenant Isolation:** Every user-owned monitor, result, incident, analytics query, notification, SSL check, and report enforces `user_id` ownership scoping.
- **AI Safety:** Optional Gemini/Groq integration sends strictly allowlisted telemetry (zero secrets/headers/query strings), clearly separating `confirmed_facts` from `possible_causes`, with deterministic fallback rules when no API key is set.
- **Reliable Metrics:** Worker/infrastructure errors are classified as `INFRA_ERROR` (`is_eligible=false`) and excluded from uptime calculations and incident triggers.

## Quick Start (Development — Docker Compose)

```bash
cp .env.example .env
# Generate ENCRYPTION_KEY:
# python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
docker compose up --build
```

Run database migrations (if starting fresh):
```bash
docker compose exec backend alembic upgrade head
```

URLs:
- Frontend: `http://localhost:5173`
- Backend API Docs: `http://localhost:8000/docs`
- Liveness: `http://localhost:8000/api/v1/health`
- Readiness (MySQL + Redis): `http://localhost:8000/api/v1/health/ready`

## Production Deployment

Use an **always-on** host (VPS with Docker Compose behind Caddy/Nginx TLS, or managed container platform with persistent worker + Beat processes—avoid sleeping serverless tiers for continuous monitoring).

```bash
# Set strong JWT_SECRET_KEY, ENCRYPTION_KEY, MYSQL_*, REDIS_*, and optional SMTP/AI keys in .env
docker compose -f docker-compose.prod.yml up -d --build
```

The production compose file automatically runs `alembic upgrade head`, disables API docs & `--reload`, enforces `COOKIE_SECURE=true` and `ALLOW_PRIVATE_TARGETS=false`, keeps a single `celery_beat` replica, and serves the built React app through Nginx with security headers.

## Local Development & Testing (Without Docker)

### Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pytest
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm test
npm run build
npm run dev
```

## Development Phases (All Complete)

- [x] **Phase 1:** System Architecture & Database Design
- [x] **Phase 2:** Project Setup, Docker Compose & Health Checks
- [x] **Phase 3:** Database Models, Alembic Migrations, JWT Auth & Auth UI
- [x] **Phase 4:** Encrypted Website & API Monitor CRUD & Management UI
- [x] **Phase 5:** SSRF-Safe HTTPX Monitoring Engine
- [x] **Phase 6:** Celery Beat Scheduler & Redis Monitoring Workers
- [x] **Phase 7:** Incident Lifecycle, Thresholds, Recovery & Incidents UI
- [x] **Phase 8:** Multi-Channel Notifications (Email/Telegram/Discord/Webhook) & Deduplication
- [x] **Phase 9:** SSL/TLS Certificate Monitoring & Expiry Warnings
- [x] **Phase 10:** Analytics APIs & Interactive Recharts SaaS Dashboard
- [x] **Phase 11:** Optional Sanitized AI Incident Analysis (Gemini / Groq + Fallback)
- [x] **Phase 12:** CSV & PDF Report Exports
- [x] **Phase 13:** Integration, Security & Frontend Component Tests
- [x] **Phase 14:** Production Docker Compose, Nginx Config & Deployment Docs
