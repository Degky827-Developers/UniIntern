# UniIntern Auth Service

The auth service is available at `http://localhost:8001`, with Swagger UI at `http://localhost:8001/docs`.

## Database setup

Apply all migrations inside the auth container:

```bash
docker compose exec auth-service alembic upgrade head
```

Inspect migration status and auth tables:

```bash
docker compose exec auth-service alembic current
docker compose exec postgres psql -U uniintern -d auth_db -c "\d users"
docker compose exec postgres psql -U uniintern -d auth_db -c "\d refresh_tokens"
docker compose exec postgres psql -U uniintern -d auth_db -c "\d email_verification_tokens"
```

## Environment configuration

Configure these auth variables in `.env`:

```dotenv
JWT_SECRET=<long-random-secret>
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=30
VERIFICATION_EXPIRE_MINUTES=10
VERIFICATION_RESEND_SECONDS=60
EMAIL_VERIFICATION_BASE_URL=http://localhost:8001/api/v1/auth/verify-email
SMTP_HOST=mailhog
SMTP_PORT=1025
SMTP_FROM=noreply@uniintern.local
SEED_ADMIN_EMAIL=admin@uniintern.edu
SEED_ADMIN_PASSWORD=<12-character-minimum-secret>
```

Recreate the auth container after changing `.env`:

```bash
docker compose up -d --force-recreate auth-service
```

The seed runner creates or promotes only the configured email to `system_admin`. It does not replace an existing account password.

## Registration

Public registration accepts `student` or `company_rep` through the role dropdown and defaults to `student`.

```json
{
  "email": "student@example.com",
  "password": "Secure123",
  "full_name": "Amina Hassan"
}
```

Password requirements:

- 8 to 128 characters.
- At least one lowercase letter.
- At least one uppercase letter.
- At least one digit.

Duplicate, normalized email addresses are rejected with `409`.

## Login and tokens

Login:

```bash
curl -X POST http://localhost:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"student@example.com","password":"Secure123"}'
```

A successful response contains `access_token`, `refresh_token`, `token_type`, and `expires_in`. Use the access token on protected endpoints:

```http
Authorization: Bearer <access_token>
```

Refresh-token rotation:

```bash
curl -X POST http://localhost:8001/api/v1/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token":"<refresh_token>"}'
```

The old refresh token is revoked after a successful refresh.

Logout requires both the Bearer access token and the matching refresh token:

```bash
curl -X POST http://localhost:8001/api/v1/auth/logout \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"refresh_token":"<refresh_token>"}'
```

## Email verification

Verification is designed to avoid email-scanner verification:

1. Registration sends a cryptographically random 32-byte token.
2. The database stores only the SHA-256 hash.
3. The token expires after `VERIFICATION_EXPIRE_MINUTES`.
4. Opening the link performs a status `GET`; it does not verify the account.
5. The frontend displays a confirmation action.
6. Confirmation uses `POST /api/v1/auth/verify-email`.

Resend responses intentionally do not disclose whether an email is registered.

```bash
curl -X POST http://localhost:8001/api/v1/auth/verify-email/resend \
  -H "Content-Type: application/json" \
  -d '{"email":"student@example.com"}'
```

## Role-based access control

Public registration roles:

- `student`
- `company_rep`

Privileged roles:

- `company_supervisor`
- `coordinator`
- `faculty_approver`
- `academic_advisor`
- `evaluator`
- `finance_officer`
- `financial_approver`
- `system_admin`

The `/api/v1/auth/admin/users` endpoint requires `system_admin`.
