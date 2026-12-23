# UniIntern Service Contracts

Shared conventions and cross-service contracts for all UniIntern microservices.

---

## 1. JWT Claims

Every authenticated request carries a Bearer token signed with `JWT_SECRET` (`HS256` by default).

```json
{
  "sub": "550e8400-e29b-41d4-a716-446655440000",
  "role": "student",
  "exp": 1733578200
}
```

| Claim | Type | Description |
|---|---|---|
| `sub` | UUID string | User primary key from `auth-service` |
| `role` | string | One of `uniintern_common.security.Role` |
| `exp` | integer | Expiration timestamp (Unix epoch seconds, UTC) |

Public registration roles: `student`, `company_rep`. The default role is `student`.

Privileged and internal roles: `company_supervisor`, `coordinator`, `faculty_approver`, `academic_advisor`, `evaluator`, `finance_officer`, `financial_approver`, and `system_admin`. These roles must be assigned by an authorized administration workflow.

---

## Auth Service API

The authentication service exposes its public and protected operations at `/api/v1/auth`.

| Operation | Method | Path | Authentication |
|---|---|---|---|
| Register | `POST` | `/api/v1/auth/register` | Public |
| Login | `POST` | `/api/v1/auth/login` | Public |
| Refresh tokens | `POST` | `/api/v1/auth/refresh` | Refresh token |
| Logout | `POST` | `/api/v1/auth/logout` | Bearer access token |
| Current user | `GET` | `/api/v1/auth/me` | Bearer access token |
| Admin user list | `GET` | `/api/v1/auth/admin/users` | `system_admin` Bearer access token |
| Resend verification | `POST` | `/api/v1/auth/verify-email/resend` | Public; rate-limited |
| Check verification | `GET` | `/api/v1/auth/verify-email` | Verification token |
| Confirm verification | `POST` | `/api/v1/auth/verify-email` | Verification token |

Login and refresh responses use snake_case fields:

```json
{
  "access_token": "<JWT>",
  "refresh_token": "<opaque-token>",
  "token_type": "bearer",
  "expires_in": 1800
}
```

Send access JWTs to protected endpoints with:

```http
Authorization: Bearer <JWT>
```

Refresh tokens are opaque, stored as SHA-256 hashes, rotated after use, and revoked on logout.

Full setup and testing details are in [`docs/auth-service.md`](auth-service.md).

---

## 2. Standard Error Format

All `HTTPException` and request validation errors return:

```json
{
  "error": {
    "code": 404,
    "message": "Student not found"
  }
}
```

---

## 3. Event Contracts (Redis Stream `events`)

Events are published to the Redis stream named `events` via `uniintern_common.events.publish(event_type, payload)` with fields `type`, `payload` (JSON string), and `ts` (Unix epoch float string).

| Event | Published by | Consumed by |
|---|---|---|
| `placement.approved` | `placement-service` | `internship-service`, `notification-service` |
| `internship.completed` | `internship-service` | `finance-service`, `notification-service` |
| `report.overdue` | `internship-service` | `notification-service` |
| `payment.status_changed` | `finance-service` | `notification-service` |
| `user.registered` | `auth-service` | `academic-service`, `notification-service` |

### Payload Examples

**`placement.approved`**
```json
{
  "placement_id": "2c1b9a20-4c9e-4c11-9d2a-8b1e2f3a4b5c",
  "student_id": "550e8400-e29b-41d4-a716-446655440000",
  "company_id": "7b2e1f10-8a4c-4d22-b1a0-1c2d3e4f5a6b",
  "approved_by": "9a8b7c6d-1234-4e5f-8a9b-0c1d2e3f4a5b",
  "start_date": "2026-06-01",
  "end_date": "2026-08-31",
  "approved_at": "2026-05-15T10:30:00Z"
}
```

**`internship.completed`**
```json
{
  "internship_id": "3d2c1b0a-5e6f-4a7b-8c9d-0e1f2a3b4c5d",
  "placement_id": "2c1b9a20-4c9e-4c11-9d2a-8b1e2f3a4b5c",
  "student_id": "550e8400-e29b-41d4-a716-446655440000",
  "completed_at": "2026-09-01T14:00:00Z"
}
```

**`report.overdue`**
```json
{
  "report_id": "4e3d2c1b-6f7a-4b8c-9d0e-1f2a3b4c5d6e",
  "internship_id": "3d2c1b0a-5e6f-4a7b-8c9d-0e1f2a3b4c5d",
  "student_id": "550e8400-e29b-41d4-a716-446655440000",
  "due_date": "2026-07-15T23:59:59Z"
}
```

**`payment.status_changed`**
```json
{
  "payment_id": "5f4e3d2c-7a8b-4c9d-0e1f-2a3b4c5d6e7f",
  "internship_id": "3d2c1b0a-5e6f-4a7b-8c9d-0e1f2a3b4c5d",
  "student_id": "550e8400-e29b-41d4-a716-446655440000",
  "old_status": "Processing",
  "new_status": "Paid",
  "changed_at": "2026-09-10T09:15:00Z"
}
```

**`user.registered`**
```json
{
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "student@university.edu",
  "role": "student",
  "registered_at": "2026-05-01T08:00:00Z"
}
```

---

## 4. API & Database Conventions

- **URL prefix**: `/api/v1/<plural-resource>` (e.g. `/api/v1/students`, `/api/v1/placements`).
- **Pagination**: Query parameters `?page=1&size=20` with response envelope:
  ```json
  {
    "items": [],
    "total": 0,
    "page": 1,
    "size": 20
  }
  ```
- **Timestamps**: UTC ISO-8601 strings (e.g. `2026-05-15T10:30:00Z`).
- **JSON casing**: `snake_case` everywhere.
- **Primary & foreign keys**: Use UUID primary keys (`uuid.uuid4`) everywhere. Every service owns its own database and stores cross-service IDs as plain UUID columns with **no** database-level foreign keys.

---

## 5. Payment Statuses

Valid payment lifecycle statuses in `finance-service`:

- `Not eligible`
- `Eligibility pending`
- `Verified`
- `Approved`
- `Awaiting budget`
- `Processing`
- `Paid`
- `Failed`
- `Reconciliation required`

> **Important:** `eligible` and `paid` are separate concepts. `Paid` specifically means a reconciled bank result has been confirmed, not merely that the student is eligible or that a transfer was initiated.

---

## 6. Source of Truth & Role List

The backend (`libs/common/uniintern_common/security.py` and this document) is the single source of truth for all API contracts, field casing (`snake_case`), pagination (`page`, `size`), error envelopes, and role names. Frontend TypeScript types in `frontend/src/types/index.ts` must mirror these definitions.

Final 10 roles:

1. `student`
2. `company_rep`
3. `company_supervisor`
4. `coordinator`
5. `faculty_approver`
6. `academic_advisor`
7. `evaluator`
8. `finance_officer`
9. `financial_approver`
10. `system_admin`
