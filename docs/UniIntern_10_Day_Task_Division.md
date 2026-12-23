# UniIntern – 10-Day Task Division (4 Members)

Internship Lifecycle Management and University–Industry Collaboration Platform
Stack: FastAPI microservices · PostgreSQL · Docker Compose · React + TypeScript + Vite + Tailwind

---

## 1. Team and ownership

| Member | Track | Role | Owns |
| --- | --- | --- | --- |
| **B1** | Backend | Backend lead | `auth-service`, `notification-service`, `finance-service`, `libs/`, `infra/`, `docker-compose.yml` |
| **B2** | Backend | Backend | `academic-service`, `placement-service`, `internship-service` |
| **F1** | Frontend | Frontend lead | UI kit, layouts, auth, admin, notifications, finance, dashboards, reports |
| **F2** | Frontend | Frontend | Coordinator setup, student portal, company portal, faculty approval, attendance, reports, evaluations |

**Pairs (agree on API shapes together):** B1 ↔ F1 (platform, finance) and B2 ↔ F2 (academic, placement, internship).

**`internship-service` is the largest service.** B2 keeps three separate modules inside it: (1) announcements/vacancies/applications, (2) attendance/tasks/weekly reports, (3) evaluation/completion. B1 helps from Day 9.

### Roles in the system (backend is the source of truth)

`student`, `company_rep`, `company_supervisor`, `coordinator`, `faculty_approver`, `academic_advisor`, `evaluator`, `finance_officer`, `financial_approver`, `system_admin`

---

## 2. Working rules

1. **One GitHub Issue per task**, assigned to its owner, labelled `backend` or `frontend` plus the service name, and attached to a milestone `Day N`.
2. **One branch per issue** (`feature/<service>-<short-name>`), one pull request, at least one reviewer from the team. Use `Closes #<issue>` in the PR so the board updates itself.
3. **API contract first.** The backend owner publishes the endpoint in Swagger by the end of the day before the frontend needs it. Until then the frontend works against MSW mocks.
4. **Contract conventions:** JSON in `snake_case`; list responses `{ "items": [], "total": 0, "page": 1, "size": 20 }`; one error shape from `libs/common` for all services; roles exactly as listed above.
5. **Shared code is reviewed by its owner:** `libs/`, `infra/`, `docker-compose.yml` → B1. UI kit, layouts, API client → F1.
6. **New service code follows `services/_template`.**
7. **Before every PR:** `ruff check .`, `ruff format --check .`, service tests (backend); `npm run lint`, `npx tsc --noEmit`, `npm run build` (frontend).
8. **Every screen has** loading, empty, and error states. Never show full bank numbers or data a role must not see.
9. **Daily 10-minute sync:** what is done, what is next, what is blocked, any contract change.
10. **Definition of done for any task:** code merged to `main`, tests or mocks in place, Swagger/UI works, no lint errors, README or docs updated when behaviour changed.

---

## 3. Overview

| Day | Theme | B1 | B2 | F1 | F2 |
| --- | --- | --- | --- | --- | --- |
| **1** | Foundation (**done**) | Libs, infra, compose | Service scaffolds, health, Alembic | App setup, layouts, API client | UI kit, demo pages |
| **2** | Identity and academic setup | Auth API | Academic setup API | Auth UI, guards | Coordinator setup UI |
| **3** | Users and student profile | MFA, user/role admin | Student profile, bank details | Admin UI | Student profile UI |
| **4** | Notifications and opportunities | Notification service | Announcements, vacancies, applications | Notification center | Browse/apply UI |
| **5** | Finance base and company side | Finance base | Company registration, self-sourced placement | Finance UI (budget, eligibility) | Company portal |
| **6** | Approvals and payment batches | Payment batches | Acceptance, faculty approval, assignments | Finance batch UI | Faculty approval UI |
| **7** | Audit and execution | Audit, events | Attendance, tasks, plan | Audit viewer, dashboards | Attendance, tasks UI |
| **8** | Reports, monitoring, security | Security, gateway | Weekly reports, evaluation, alerts | Role dashboards | Report review, monitoring UI |
| **9** | Completion and reporting | Reports, reconciliation | Final report, completion, record | Reports UI | Evaluation, completion UI |
| **10** | Integration and demo | Full stack test, docs | API end-to-end test | UI end-to-end, demo | UI end-to-end, bug fixes |

---

## Day 1 – Foundation (COMPLETED)

Day 1 was finished before the team split. The ownership below shows who maintains each area from now on.

### Backend

**B1 – platform**
- [x] Shared library `libs/common` (`uniintern_common`): error handlers and one error response shape, JWT/security helpers and role enum, event helpers, tests (17 passing).
- [x] `infra/`: shared `Dockerfile.service`, `postgres/init.sql` that creates the six service databases.
- [x] `docker-compose.yml`: Postgres, Redis, MinIO, MailHog, six backend services (ports 8001–8006), frontend (8080).
- [x] Root files: `.env.example`, `.gitignore`, `.gitattributes`, `ruff.toml`, root `README.md`.

**B2 – services**
- [x] `services/_template` and six services (auth, academic, placement, internship, finance, notification) with `app/` (config, database, main, models, schemas, routers/health), `alembic/`, `tests/`, `requirements.txt`.
- [x] Per-service settings from environment (pydantic-settings), SQLAlchemy engine/session, Alembic environment.
- [x] `GET /health` with database check (200 / 503), Swagger at `/docs`, `/openapi.json`, CORS from environment, request logging.
- [x] Tests per service (4 each, 24 total) passing; `ruff check` clean.

### Frontend

**F1 – application**
- [x] Vite + React + TypeScript (strict) + Tailwind, ESLint, Prettier, `@/` alias, `.env.example`.
- [x] `AuthLayout`, `AppLayout`, router with `/login`, `/register`, `/dashboard`, `/403`, `/404`, catch-all.
- [x] API client (Axios, bearer token, 401 handling, `ApiError`), `generate:api` script, TanStack Query provider, `AuthProvider`/`useAuth`, session storage helper, MSW (dev only), `/api-check` page.
- [x] Frontend `Dockerfile` (multi-stage + nginx) and README.

**F2 – UI kit**
- [x] `Button`, `Input`, `Select`, `Textarea`, `Checkbox`, `FormField`, `Modal`, `ConfirmDialog`, `Toast`/`useToast`, `StatusBadge`, `Card`, `PageHeader`, `Spinner`, `EmptyState`, `ErrorState`, `DataTable`, barrel export.
- [x] `/ui-demo` page with React Hook Form + Zod example.

### Day 1 carry-over (from the checker report, do at the start of Day 2)

| # | Item | Owner |
| --- | --- | --- |
| 1 | Run `ruff format .`; `ruff format --check .` must pass | B1 |
| 2 | Align the frontend contract with the backend: 10 roles, `snake_case` fields, `size` instead of `pageSize`; update MSW handlers; note it in `docs/contracts.md` | F1 (with B1 review) |
| 3 | Add root `.dockerignore`; add `node_modules/` to the root `.gitignore` | B1 |
| 4 | Non-root user in `Dockerfile.service`; `--reload` only as a dev override | B1 |
| 5 | Healthchecks for services, frontend and MinIO; `frontend` waits for `auth-service` healthy | B1 |
| 6 | Postgres host port configurable (default 5433) to avoid local conflicts; pin the MinIO image | B1 |
| 7 | Add a README to each service; add `generate:api` to the frontend README; fix test and port sections in the root README | B2 (services), F1 (frontend), B1 (root) |
| 8 | Run `alembic upgrade head` in each service with Docker running; add a baseline revision only if it errors without one | B2 |
| 9 | Run the full live check with Docker running (compose up, `/health`, `/docs`, CORS, restart persistence) | B1 |

---

## Day 2 – Identity and academic setup

**Goal:** users can register and log in with a real token; coordinators can configure the academic structure.

### B1 – `auth-service`
- Models: `users` (id, email, password_hash, full_name, role, is_active, is_email_verified, created_at), `refresh_tokens`.
- Endpoints: `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `POST /auth/verify-email`, `GET /auth/me`.
- Secure password hashing, JWT access + refresh tokens using helpers from `libs/common`, role claim in the token.
- Email verification token flow (sent later through notification-service; log the link for now).
- First Alembic migration; tests for register, login, wrong password, refresh, `/auth/me`.
- **Done when:** Swagger shows all endpoints, tests pass, a token from login works on `GET /auth/me`.

### B2 – `academic-service`
- Models: `universities`, `departments`, `academic_years`, `programs` (internship program with dates, duration, rules).
- CRUD endpoints for each (list with pagination, get, create, update, deactivate), restricted to `coordinator` and `system_admin` for writes.
- Shared dependency from `libs/common` that reads the JWT and checks the role.
- Initial Alembic migration; tests for CRUD and role checks.
- **Done when:** a coordinator token can create a department and program; a student token gets 403.

### F1 – Authentication UI
- Login, register, verify-email pages (React Hook Form + Zod), error messages from `ApiError`.
- Connect `AuthProvider` to the real endpoints (keep mocks behind `VITE_USE_MOCKS`).
- `ProtectedRoute` and `RoleRoute` guards, redirect to `/403` and `/login`.
- Role-based sidebar configuration (menu per role).
- Extend `DataTable` with pagination controls and simple column filters.
- **Done when:** login redirects by role, a guarded route blocks the wrong role.

### F2 – Coordinator setup UI
- Pages: academic years, departments, programs (list, create, edit, deactivate) using `DataTable`, `Modal`, `FormField`.
- Query hooks with TanStack Query; use MSW mocks until B2 publishes endpoints.
- **Done when:** a coordinator can create and edit all three entities against the mock or real API.

---

## Day 3 – Users and student profile

**Goal:** privileged accounts are protected; students have a complete, verified profile.

### B1 – `auth-service`
- MFA for privileged roles (admin, finance officer, financial approver, faculty approver): TOTP setup, verify, and login challenge.
- Admin endpoints: list users (filters, pagination), change role, activate/deactivate, create staff accounts.
- Tests for MFA flow and for role-change permissions.

### B2 – `academic-service`
- Model `student_profiles`: student_id, department_id, year, GPA (read-only, from academic records), phone, skills, CV link, plus `bank_details` (bank name, account holder, account number).
- Bank account number stored encrypted; responses return only a masked value (last 4 digits).
- Endpoints: `GET/PUT /students/me/profile`, `PUT /students/me/bank-details`, coordinator list and view of student profiles.
- Students cannot edit fields marked as verified academic data.
- Tests for masking, encryption round trip, and permission rules.

### F1 – Admin UI
- User list with filters and pagination, role change, activate/deactivate, create staff account.
- MFA setup screen (QR code, code entry) and MFA step on login.

### F2 – Student profile UI
- Profile form with completion percentage, read-only verified fields, bank details form (masked display).
- Profile completion indicator on the student area.

---

## Day 4 – Notifications and opportunities

**Goal:** the system can send notifications; students can see announcements and apply.

### B1 – `notification-service`
- Models: `notifications` (user_id, type, title, body, read_at, created_at).
- Endpoints: list my notifications, mark as read, unread count.
- Email delivery through MailHog (SMTP) with a simple template; an internal endpoint or event consumer for other services to create notifications.
- Tests for creating, listing, and marking as read.

### B2 – `internship-service` (module 1)
- Models: `announcements`, `vacancies`, `applications`.
- Endpoints: publish announcement (coordinator), list/search vacancies (students), apply, withdraw, list my applications, application status.
- Application statuses: pending, accepted, rejected, returned.
- Tests for apply rules (deadline, duplicate application).

### F1 – Notification center
- Bell icon with unread count in the top bar, notification list page, mark as read.

### F2 – Opportunities UI
- Announcements and vacancies list with search and filters, vacancy detail, apply flow, "My applications" page with `StatusBadge`.

---

## Day 5 – Finance base and company side

**Goal:** finance rules exist; companies can register and be verified; students can submit self-sourced placements.

### B1 – `finance-service`
- Models: `budgets` (program, amount, allocated), `payment_records` (student, program, amount, status), payment status enum: not_eligible, eligibility_pending, verified, approved, awaiting_budget, processing, paid, failed, reconciliation_required.
- Rules: eligibility check (placement approved, attendance threshold, reports submitted) as a service function; bank-detail check (present, valid format).
- Endpoints: configure budget, list eligible students, verify bank information.
- Keep "eligible" and "paid" as separate statuses.
- Tests for eligibility and bank checks.

### B2 – `placement-service`
- Models: `companies` (name, registration info, contact, status: pending/verified/rejected), `placements` (student, company, source: university-vacancy / self-sourced, status).
- Endpoints: register company, coordinator verification queue (approve/reject), student submits self-sourced placement, list my placements.
- Tests for company verification and self-sourced submission.

### F1 – Finance UI
- Budget configuration form, eligible students table, bank-check result column with `StatusBadge`.

### F2 – Company portal
- Company registration, company profile, vacancy create/edit/list, applications list for review.
- Self-sourced placement form for students.

---

## Day 6 – Approvals and payment batches

**Goal:** the placement approval chain works end to end; finance can create and approve payment batches.

### B1 – `finance-service`
- Models: `payment_batches`, `batch_items`.
- Endpoints: create batch (includes the eligibility and bank checks), approve/reject batch (financial approver only), process batch with **simulated** results (paid/failed), student view of own payment status.
- Prevent duplicate payments for the same student and period.
- Tests for batch creation, approval permissions, duplicate prevention.

### B2 – `placement-service` and `internship-service`
- Company accepts/rejects an applicant, uploads an acceptance letter (file stored in MinIO).
- Faculty approver: approve, reject, return for correction (with reason); eligibility and company authenticity checks recorded.
- Assign academic advisor and company supervisor.
- Tests for each approval transition and for invalid transitions.

### F1 – Finance batch UI
- Create batch (select eligible students), batch detail, approve/reject (with `ConfirmDialog` and reason), processing result, student payment status page.

### F2 – Approval UI
- Company: accept/reject applicant, acceptance letter upload.
- Faculty approval queue with detail view and approve/reject/return actions.
- Advisor and supervisor assignment screen.

---

## Day 7 – Audit trail and internship execution

**Goal:** important actions are traceable; interns can record attendance and tasks.

### B1 – Platform
- Audit log helper in `libs/common` (who, what, when, before/after summary) used by all services; audit table and `GET /audit` for admins (in auth-service or a dedicated module).
- Service-to-service authentication (internal token).
- Cross-service events: placement approved, payment status changed, report overdue → create notifications.
- Tests for audit entries and event delivery.

### B2 – `internship-service` (module 2)
- Attendance: student check-in/out, statuses (present, absent, late, excused, pending verification, approved), supervisor verification, original records kept and corrections tracked.
- Tasks: supervisor assigns tasks, student updates progress.
- Internship plan: advisor and supervisor define goals, tasks, schedule.
- Tests for attendance rules and verification flow.

### F1 – Audit and dashboards
- Audit log viewer (filters by user, action, date).
- Coordinator and admin dashboards (counts, recent activity).

### F2 – Execution UI
- Student attendance page (check-in/out, history, status), supervisor verification list.
- Tasks pages for student and supervisor, internship plan view.

---

## Day 8 – Reports, evaluation, monitoring, and security

**Goal:** weekly reporting and monitoring work; the platform is hardened.

### B1 – Security and gateway
- Rate limiting on login and sensitive endpoints, input validation review, masking of sensitive fields in logs and responses.
- Consistent CORS and error format across all services.
- Gateway or single entry point in `infra/` (so the frontend and OpenAPI generation use one base URL); health checks for all services.
- Security tests (rate limit, unauthorized access, role boundaries).

### B2 – `internship-service` (modules 2–3)
- Weekly reports: student submit, supervisor and advisor review, feedback, status.
- Evaluation: supervisor and advisor evaluation endpoints, criteria and scores.
- Rule-based alerts: missing attendance, overdue report, internship ending soon (scheduled check or on-demand endpoint).
- Optional AI-lite report draft helper (human confirms; original input kept) — only if time allows.
- Tests for reports, evaluation permissions, and alert rules.

### F1 – Role dashboards
- Dashboards for student, company, faculty, and finance roles using real API data, with loading/empty/error states.

### F2 – Reports and monitoring UI
- Weekly report form and history, review and feedback screens for supervisor and advisor.
- Monitoring page for coordinator and faculty with alert list and filters.

---

## Day 9 – Completion and reporting

**Goal:** the internship can be completed and recorded; institutional and financial reports are available.

### B1 – Reports and finance close
- Report endpoints (institutional, department, company, financial) with filters and export (CSV).
- Reconciliation: import/mark transaction results, retry failed payment, reconciliation-required status.
- Help B2 with completion endpoints and cross-service checks.

### B2 – Completion
- Final report submission and self-evaluation.
- Completion confirmation by supervisor, approval by coordinator/faculty (requires all evaluations).
- Verified internship record created and archived after completion.
- Tests for the completion rules and the verified record.

### F1 – Reports UI
- Report pages with filters and export; reconciliation screen (failed payments, retry).

### F2 – Evaluation and completion UI
- Final report upload, self-evaluation form, supervisor and advisor evaluation forms, completion approval screen, student verified record page.

---

## Day 10 – Integration, testing, and demo

**Goal:** the full flow works on a clean machine and the team can demo it.

### B1
- Clean-clone test: `docker compose up --build`, all containers healthy, `/health` and `/docs` for every service.
- Update root README, ports table, environment variables, architecture notes in `docs/`.
- Fix cross-service issues found during testing.

### B2
- End-to-end API test: register → profile → apply → accept → faculty approval → attendance → report → evaluation → completion.
- Fix bugs in academic, placement, internship services.

### F1
- End-to-end UI test for admin, finance, notification flows; responsive and low-bandwidth check.
- Prepare the demo script and test accounts for every role.

### F2
- End-to-end UI test for student, company, faculty flows; fix UI bugs.
- Accessibility and empty/error state pass on all pages.

### Everyone
- Final review of open issues, close or move to a backlog (V2).
- Tag the MVP release on `main`.

---

## 4. Cut line (if time runs short)

Drop in this order:
1. AI-lite weekly report draft helper
2. QR attendance
3. Reconciliation screen and retry
4. Advanced exports
5. Extra dashboards (keep student, coordinator, finance)

**Protect the core flow:** apply → approve → attend → report → evaluate → payment status.

---

## 5. Out of scope for this 10-day MVP

Live bank API transfers, predictive analytics, automated decisions of any kind, mobile apps, SMS/WhatsApp/Telegram delivery, jury/presentation workflow, student information system integration.
