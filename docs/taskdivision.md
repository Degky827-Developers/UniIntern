Here's a plan for **6 backend services plus a gateway**, built over 10 days by 3 people.

One thing to flag first. Your documentation recommends a modular monolith for the MVP, because microservices add overhead (service-to-service auth, deployment, debugging across services). With 3 people and 10 days, that cost is real. You can still do microservices if you keep them simple:

- One shared service template, so every service looks the same.
- One Postgres server with a **separate database per service**, and no cross-database joins.
- JWT verified locally in each service, with no auth call per request.
- Plain REST between services, plus Redis events only for notifications.

If you fall behind by Day 6, merge services rather than push harder.

## Services (6 + gateway)

| #   | Service                        | Owns                                                                                                                                                  | Port |
| --- | ------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------- | ---- |
| 0   | **gateway** (Traefik or Nginx) | Routing `/api/<service>/...`, CORS                                                                                                                    | 8000 |
| 1   | **auth-service**               | Users, roles, login, JWT, refresh, MFA for privileged roles, user management                                                                          | 8001 |
| 2   | **academic-service**           | University, departments, academic years, programs, announcements, student profiles, bank details, advisors                                            | 8002 |
| 3   | **placement-service**          | Companies, vacancies, applications, self-sourced placement, company acceptance and letter upload, faculty approval, advisor and supervisor assignment | 8003 |
| 4   | **internship-service**         | Internship plan, attendance, tasks, weekly reports, monitoring alerts, final report, evaluations, completion, verified record                         | 8004 |
| 5   | **finance-service**            | Budget, eligibility, bank checks, payment batches, approval, simulated payment, student payment status                                                | 8005 |
| 6   | **notification-service**       | In-app and email notifications, audit log, consuming events                                                                                           | 8006 |

Infrastructure containers: PostgreSQL, Redis (events and job queue), MinIO (private file storage), Mailhog (test email), and later the React app.

Every service exposes its own Swagger UI at `/docs`. The gateway makes them reachable at `/api/auth/docs`, `/api/placement/docs`, and so on.

## Task division

| Person                    | Owns                                                                    | Why                                        |
| ------------------------- | ----------------------------------------------------------------------- | ------------------------------------------ |
| **A: Platform**           | gateway, auth-service, notification-service, Docker, shared library, CI | Everyone depends on this first             |
| **B: Front of lifecycle** | academic-service, placement-service                                     | Setup, registration, placement, approval   |
| **C: Back of lifecycle**  | internship-service, finance-service                                     | Execution, monitoring, evaluation, payment |

A has the lighter service load because A also carries infrastructure, integration, and the React scaffold at the end.

## Day-by-day plan

| Day                   | A (Platform)                                                                                           | B (Academic + Placement)                                                                 | C (Internship + Finance)                                                               |
| --------------------- | ------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| **1** (all together)  | Repo layout, docker-compose with Postgres, Redis and MinIO, `.env` conventions                         | Design the ERD for academic and placement                                                | Design the ERD for internship and finance                                              |
| **2**                 | Service template (FastAPI, SQLAlchemy 2, Alembic, Pydantic), auth models, register and login, JWT      | Academic models and migrations; university, department, program, academic year endpoints | Internship and attendance models and migrations                                        |
| **3**                 | Role-based dependency `require_role()` in the shared lib, user management, seed admin, gateway routing | Announcements, student profile, encrypted bank details                                   | Internship plan, attendance record and verify                                          |
| **4**                 | Notification service: in-app, email via Mailhog, Redis event consumer                                  | Company registration and verification, vacancies                                         | Tasks, weekly reports and review                                                       |
| **5**                 | Audit log, MinIO file upload helper, MFA for privileged roles                                          | Applications, self-sourced placement, company acceptance with letter upload              | Final report, self-evaluation, supervisor and advisor evaluation                       |
| **6**                 | Events wiring (placement approved, report overdue, payment status)                                     | Faculty approval (approve, reject, return), advisor and supervisor assignment            | Rule-based alerts (missing attendance, overdue report, ending soon) as a scheduled job |
| **7**                 | Reporting endpoints and dashboards that call other services                                            | Coordinator and faculty dashboard endpoints                                              | Completion approval, verified record; finance eligibility, bank check, batches         |
| **8**                 | End-to-end integration testing across all services                                                     | Fix integration issues, validation rules                                                 | Batch approval, simulated payment, payment status, reconciliation                      |
| **9**                 | Rate limiting, CORS, security review, React scaffold with a client generated from the OpenAPI specs    | `pytest` on the placement flow, seed data                                                | `pytest` on the attendance, report and payment flows                                   |
| **10** (all together) | Freeze, README, `docker compose up` works from scratch                                                 | Demo data                                                                                | Demo script and bug fixes; tag `v0.1-backend`                                          |

## Rules to agree on Day 1

1. **Repo layout:** `/services/<name>/app`, `/libs/common` (JWT check, error format, logging), `/infra`, `/docs`.
2. **Git:** `main` is protected. Use `feature/<service>-<task>` branches, small PRs, and one reviewer from another person.
3. **API conventions:** `/api/v1/...`, a consistent error JSON, pagination, and UTC timestamps.
4. **JWT claims:** `sub`, `role`, `exp`. Agree on this contract on Day 1, since every service relies on it.
5. **Service-to-service calls:** only via REST with a service token, or via events. Never read another service's database.
6. **Payment statuses:** copy them exactly from your documentation section 8, keeping "eligible" and "paid" separate.
7. **Contract first:** write the Pydantic schemas first, so the Swagger docs are available to everyone, including the frontend, from Day 2.

## Scope cuts to keep the 10 days realistic

Skip these in the backend MVP: real bank integration, the AI report helper, QR and geolocation attendance, SMS and WhatsApp, secure external company links, and jury workflow. They are V2 or later in your own scope, and the AI-lite helper is optional.

React starts properly on Day 11. By then you will have stable Swagger specs to generate a typed API client from.

If you'd like, I can write the repo skeleton next: folder structure, the `docker-compose.yml` with all services, and the FastAPI service template you can copy into each one.
