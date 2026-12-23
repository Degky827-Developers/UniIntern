# UniIntern

University internship management platform built as FastAPI microservices.

## Prerequisites

- Docker & Docker Compose
- Git

## Quick Start

```bash
cp .env.example .env
docker compose up -d --build
```

> **Note on `init.sql`:** PostgreSQL runs `infra/postgres/init.sql` only on first volume creation. If you change the database list later, reset the volume with:
> ```bash
> docker compose down -v
> docker compose up -d --build
> ```

## Service & Infra URLs

| Component | URL | Database |
|---|---|---|
| `auth-service` (Swagger) | http://localhost:8001/docs | `auth_db` |
| `academic-service` (Swagger) | http://localhost:8002/docs | `academic_db` |
| `placement-service` (Swagger) | http://localhost:8003/docs | `placement_db` |
| `internship-service` (Swagger) | http://localhost:8004/docs | `internship_db` |
| `finance-service` (Swagger) | http://localhost:8005/docs | `finance_db` |
| `notification-service` (Swagger) | http://localhost:8006/docs | `notification_db` |
| `frontend` (React + Nginx) | http://localhost:8080 | — |
| Mailhog UI | http://localhost:8025 | — |
| MinIO Console | http://localhost:9001 | — |

Every backend service also exposes `GET /health` returning `{"status": "ok", "service": "<service-name>", "database": "ok"}`.

## Folder Structure

```text
UniIntern/
├── docs/              # Architecture, contracts, and project documentation
├── frontend/          # React + TypeScript + Vite web application
├── infra/             # Shared Dockerfiles and Postgres init scripts
├── libs/common/       # Shared Python package (JWT security, error handlers, Redis events)
├── services/          # FastAPI microservices (auth, academic, placement, internship, finance, notification)
├── docker-compose.yml # Full stack orchestration
└── ruff.toml          # Shared Python linter configuration
```

## Running Tests & Linting

### Backend (Python)

```bash
.venv/Scripts/python.exe -m pytest libs/common/tests services/auth-service/tests
.venv/Scripts/python.exe -m ruff check libs services
```

### Frontend (React + TypeScript)

```bash
cd frontend
npm install
npm run lint
npm run build
```

## Creating a New Service from the Template

```bash
cp -r services/_template services/<new-service>
```

1. Update `service_name` in `services/<new-service>/app/config.py`.
2. Add the database to `infra/postgres/init.sql` (and reset the Postgres volume if already initialized).
3. Add the service entry to `docker-compose.yml` with a unique host port and `DATABASE_NAME`.

## Running Alembic Migrations

Run Alembic inside the target service container:

```bash
docker compose exec auth-service alembic revision --autogenerate -m "init"
docker compose exec auth-service alembic upgrade head
```

## Repo & Branch Conventions

- `main` is protected — do not push directly to `main`.
- Branch naming: `feature/<service>-<task>` (e.g. `feature/auth-jwt-login`).
- Keep PRs small and focused on one service or shared contract.
- Never commit `.env` or real secrets; `.env.example` holds placeholder values only.
- See [`docs/contracts.md`](docs/contracts.md) for JWT claims, error format, Redis events, API conventions, and payment statuses.
- See [`docs/auth-service.md`](docs/auth-service.md) for authentication setup, seeded admin configuration, token usage, and verification flows.
