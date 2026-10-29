# Task Manager API
![CI](https://github.com/ArosevMaxim/task-manager-api/actions/workflows/ci.yml/badge.svg)

*(Note: UI screenshots are in Russian, but the codebase, API, and documentation follow English standards).*

A time-scheduling task manager featuring a FastAPI REST backend, Celery background tasks, and a web interface with three views: list, kanban, and weekly calendar.

![Kanban](docs/kanban.png)
![Calendar](docs/calendar.png)

---

## Features

- **Secure Auth**: JWT-based registration and login. User data is strictly isolated at the database query level.
- **Rich Task Model**: Tasks include description, category, start time, deadline, or relative duration.
- **Smart State Transitions**: Three states (scheduled, in progress, completed) with side effects. E.g., moving to "in progress" records the actual start time and converts relative duration into a hard deadline.
- **On-the-fly Overdue Calculation**: Overdue status is computed dynamically on every response, not stored in the DB, preventing data desynchronization.
- **Recurring Tasks**: Daily, weekly, monthly schedules handled by a background planner.
- **Auto-transition**: Tasks automatically move to "in progress" when their scheduled start time is reached.
- **Advanced Filtering & Caching**: Filter by status, category, and time range. Includes cached counters for performance.
- **Interactive UI**: List view, drag-and-drop kanban, and a weekly calendar with mouse-driven hour selection.

## Tech Stack

| Layer | Technologies |
|---|---|
| **Language** | Python 3.11 |
| **API** | FastAPI, Pydantic v2 |
| **Database** | PostgreSQL 15, SQLAlchemy 2.0 (async), asyncpg, Alembic |
| **Auth** | PyJWT, bcrypt |
| **Background Tasks** | Celery, Celery Beat, Redis |
| **Caching** | Redis |
| **Testing** | pytest, pytest-asyncio, httpx, aiosqlite |
| **Code Quality** | ruff, mypy |
| **Infrastructure** | Docker, Docker Compose, GitHub Actions |
| **Frontend** | HTML, CSS, JavaScript (ES modules, zero build tools) |

## Getting Started

### In the browser (no local setup)
1. Click **Code** → **Codespaces** → **Create codespace on main**.
2. Once the environment is ready, run:
   ```bash
   docker compose up --build
   ```
3. The app will be available on the forwarded port 8000.

### Local setup
Requires only Docker.

```bash
git clone https://github.com/ArosevMaxim/task-manager-api.git
cd task-manager-api
cp .env.example .env
docker compose up --build
```

This spins up 5 services: PostgreSQL, Redis, API, Celery worker, and Celery Beat scheduler. Migrations are applied automatically on startup.

- **Web Interface**: http://localhost:8000/
- **Swagger UI**: http://localhost:8000/docs

> **Security Note**: `.env.example` contains defaults for local dev. For any real-world usage, generate new secrets:  
> `python -c "import secrets; print(secrets.token_urlsafe(48))"`

## Project Structure

```text
app/
├── api/v1/endpoints/   # HTTP layer: routes, status codes
├── core/               # Config, DB engine, security, cache, logging, Celery setup
├── crud/               # DB operations and business logic for state transitions
├── models/             # SQLAlchemy table definitions
├── schemas/            # Pydantic validation (input/output)
└── tasks/              # Periodic Celery tasks
alembic/versions/       # Database migrations
tests/                  # Unit and integration tests
static/                 # Frontend assets
```
*This layered architecture allows swapping storage engines without touching routes, and centralizes state-transition side effects.*

## Key Endpoints

| Method | Path | Description |
|---|---|---|
| POST | `/api/v1/auth/register` | User registration |
| POST | `/api/v1/auth/login` | Obtain JWT token |
| GET | `/api/v1/auth/me` | Get current user profile |
| GET | `/api/v1/tasks` | List tasks (filters: `status`, `category_id`, `overdue`, `from`, `to`) |
| POST | `/api/v1/tasks` | Create a new task |
| PATCH | `/api/v1/tasks/{id}` | Partial update |
| DELETE | `/api/v1/tasks/{id}` | Delete task |
| GET | `/api/v1/tasks/stats` | Get cached status counters |
| GET/POST/DELETE | `/api/v1/categories` | Manage categories |
| GET/POST/PATCH/DELETE | `/api/v1/recurring` | Manage recurring rules |

## Architectural Decisions & Trade-offs

- **Overdue is not stored in the DB**. It is derived from existing data (`due_at < now AND status != completed`). A periodic task updating a flag would be redundant caching and a source of desync. The `is_overdue` field is computed in the response schema, guaranteeing accuracy.
- **Status reflects human intent, not time**. Adding a fourth "overdue" state would erase the information that a task was actively being worked on. State and overdue status are independent characteristics.
- **Celery handles only what cannot be computed on the fly**: creating recurring tasks and auto-transitioning tasks whose start time has arrived.
- **Scheduler Idempotency**. The recurring rule stores the last execution time. A worker restart will not create duplicates. The planner looks for the last *passed* moment, not the next future one, preventing missed tasks after downtime.
- **Graceful Cache Degradation**. All Redis calls are wrapped in error handling with a 0.2s timeout. If the cache is down, the app falls back to the database instead of crashing or hanging. Cache keys are user-specific with a 1-minute TTL.
- **Modern Auth Libraries**. Used `PyJWT` instead of `python-jose`, and `bcrypt` directly instead of `passlib` (the latter has known compatibility issues with modern bcrypt and is largely unmaintained).
- **Prevention of User Enumeration**. Identical error responses for "wrong password" and "non-existent email".
- **Security by Design in CRUD**. Owner filtering is baked directly into database queries, not checked in handlers. It's impossible to forget this check; a foreign object simply won't be found (returning 404, not 403).
- **Zero-Bundler Frontend**. ES modules are loaded directly by the browser. For a project of this scale, an npm build pipeline would add more complexity than value.

## Known Simplifications (Areas for Improvement)

- Integration tests use SQLite for speed and no container dependency, but miss PostgreSQL-specific features (native enums, timezones). *Fix: migrate to `testcontainers`.*
- Celery tasks do not explicitly invalidate the stats cache. After a scheduled task creation, counters may lag by up to 1 minute (cache TTL).
- Tokens are stored in `sessionStorage`. While functional, `httpOnly` cookies with CSRF protection would be more secure against XSS.
- Beat schedule is stored in a file inside the container. Production setups should use `celery-redbeat` with Redis persistence.
- Migrations run on app container startup. For multiple replicas, this should be extracted to a separate deployment step (e.g., init container).
- Consistency of recurring rule fields (e.g., day of week required for weekly) is validated in Pydantic, not via DB constraints.

## Roadmap

- [ ] State transition history log for analytics (time spent in each status).
- [ ] Deferred CSV export task with status tracking.
- [ ] Refresh tokens and session revocation.
- [ ] Full integration tests on real PostgreSQL via `testcontainers`.
