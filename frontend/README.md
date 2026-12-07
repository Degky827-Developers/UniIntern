# UniIntern Frontend

React + TypeScript frontend for **UniIntern**, a university internship management platform.

## Tech Stack

- **Build & UI**: Vite, React, TypeScript (`strict` mode), Tailwind CSS, `lucide-react`
- **Routing & Data**: React Router, TanStack Query, Axios
- **Forms & Validation**: React Hook Form, Zod, `@hookform/resolvers`
- **Code Quality**: ESLint, Prettier, `@/` path alias to `src/`

## Running Locally

1. Copy `.env.example` to `.env` and adjust `VITE_API_BASE_URL` if needed:

   ```bash
   cp .env.example .env
   ```

2. Install dependencies and start the dev server:

   ```bash
   npm install
   npm run dev
   ```

3. Useful scripts:
   - `npm run dev` — start Vite dev server
   - `npm run build` — type-check (`tsc -b`) and build production bundle
   - `npm run lint` — run ESLint
   - `npm run format` — format files with Prettier
   - `npm run format:check` — check Prettier formatting

## Running in Docker

Build and run the multi-stage image (Node builder + Nginx static server):

```bash
docker build -t uniintern-frontend --build-arg VITE_API_BASE_URL=http://localhost:8001 .
docker run -p 8080:80 uniintern-frontend
```

Then open `http://localhost:8080`.

## Folder Structure & Rules

```text
src/
  app/            # App entry setup: router, providers, layouts, top-level pages
  components/ui/  # Reusable, domain-agnostic UI primitives (Button, Input, Modal, etc.)
  features/       # Role/domain modules (auth, student, company, faculty, finance, admin)
  lib/            # Shared utilities and configured clients (api.ts, utils.ts)
  types/          # Shared TypeScript types across features
  hooks/          # Shared custom React hooks
```

**Dependency rules:**

- `components/ui/`, `lib/`, `types/`, and `hooks/` must not import from `features/` or `app/`.
- Features should be self-contained and only import from `@/components/ui`, `@/lib`, `@/types`, or `@/hooks`.
- Use the `@/` path alias for imports from `src/` (avoid deep relative paths like `../../../`).

## How to Add a Feature

1. Create subfolders inside `src/features/<feature-name>/` as needed:
   - `api/` — Axios calls and TanStack Query hooks
   - `components/` — feature-specific components
   - `pages/` — route-level views for the feature
   - `schemas/` — Zod validation schemas
   - `types/` — feature-specific TypeScript types
2. Register the feature's routes in `src/app/router.tsx` under the appropriate layout (`AuthLayout` or `AppLayout`).
3. Add any role-based navigation links in `AppLayout`.

## Naming Conventions

- **Components & Pages**: `PascalCase.tsx` (e.g., `LoginPage.tsx`, `AuthLayout.tsx`)
- **Hooks**: `camelCase.ts` prefixed with `use` (e.g., `useDebounce.ts`)
- **Utilities, schemas, API modules**: `camelCase.ts` or `kebab-case.ts` consistently within a folder (e.g., `api.ts`, `utils.ts`)
- **Types & Interfaces**: `PascalCase`
