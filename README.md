# InternTrack

[![CI](https://github.com/ShayanAgha/Intern-Track/actions/workflows/ci.yml/badge.svg)](https://github.com/ShayanAgha/Intern-Track/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12-blue)
![Django](https://img.shields.io/badge/django-5.2%20LTS-0c4b33)
![PostgreSQL](https://img.shields.io/badge/postgresql-16-336791)

**InternTrack** is a university internship application tracker for students, employers, and placement officers. Students maintain a profile and CV, discover approved internships, apply, and follow their progress. Employers register a company, publish postings, and review applicants. Placement officers approve companies and postings and monitor placement activity across the university.


## Contents

- [Screenshots](#screenshots)
- [Features](#features)
- [Technology](#technology)
- [Quick start (Docker)](#quick-start-docker)
- [Demo data and walkthrough](#demo-data-and-walkthrough)
- [Local development](#local-development)
- [Configuration](#configuration)
- [Tests and code quality](#tests-and-code-quality)
- [Real-time notifications](#real-time-notifications)
- [Architecture](#architecture)
- [Key business rules](#key-business-rules)
- [Security](#security)
- [Project structure](#project-structure)
- [Documentation](#documentation)
- [Troubleshooting](#troubleshooting)
- [Project status](#project-status)

## Screenshots

| | |
|---|---|
| ![InternTrack screenshot 1](docs/screenshots/screenshot-01.png) | ![InternTrack screenshot 2](docs/screenshots/screenshot-02.png) |
| ![InternTrack screenshot 3](docs/screenshots/screenshot-03.png) | ![InternTrack screenshot 4](docs/screenshots/screenshot-04.png) |
| ![InternTrack screenshot 5](docs/screenshots/screenshot-05.png) | ![InternTrack screenshot 6](docs/screenshots/screenshot-06.png) |
| ![InternTrack screenshot 7](docs/screenshots/screenshot-07.png) | ![InternTrack screenshot 8](docs/screenshots/screenshot-08.png) |
| ![InternTrack screenshot 9](docs/screenshots/screenshot-09.png) | ![InternTrack screenshot 10](docs/screenshots/screenshot-10.png) |

## Features

| Role | Capabilities |
|---|---|
| **Student** | Register with a student ID; maintain a profile and skills; upload versioned PDF CVs; search open internships by keyword, location, work mode and skill; apply with a cover note; withdraw; follow status history and interview details; receive live notifications. |
| **Employer** | Register a company and wait for officer approval; resubmit after a rejection; create, edit, submit and close postings; review applicants against an immutable snapshot of their profile and CV; move applications through the review workflow; schedule and reschedule interviews; select candidates within the posting's capacity. |
| **Placement officer** | Approve or reject companies and postings with reasons; review re-approval requests; monitor placement totals and per-posting fill rates; browse and filter the full audit log. |

Across all roles: role-specific dashboards, persisted notifications with live WebSocket delivery, and an immutable audit trail of high-impact actions.

Out of scope: automated candidate ranking, external job-platform integrations, built-in video interviews, and multi-university support.

## Technology

- **Backend:** Python 3.12, Django 5.2 LTS
- **Database:** PostgreSQL 16 (required for row-level locking)
- **Real time:** Django Channels, Daphne, Redis 7
- **Cache:** Redis (shared login-lockout counters)
- **Frontend:** Django templates, Bootstrap 5.3 and Bootstrap Icons (vendored, no CDN), custom CSS, a small vanilla JavaScript client
- **Static files:** WhiteNoise
- **Quality:** pytest, pytest-django, pytest-cov, factory-boy, freezegun, Ruff (pinned to 0.14.3)
- **Delivery:** Docker Compose for local and demo use, GitHub Actions for CI

## Quick start (Docker)

Requirements: Docker Desktop with Docker Compose v2.

### For End Users: Deploy from Docker Hub

**Fastest way to test or deploy InternTrack** (once published to Docker Hub):

```sh
# Create deployment directory
mkdir interntrack && cd interntrack

# Download configuration files
curl -O https://raw.githubusercontent.com/ShayanAgha/Intern-Track/main/docker-compose.hub.yml
curl -O https://raw.githubusercontent.com/ShayanAgha/Intern-Track/main/.env.example
mv docker-compose.hub.yml docker-compose.yml

# Configure
cp .env.example .env
# Edit .env and set DJANGO_SECRET_KEY and POSTGRES_PASSWORD

# Start (pulls pre-built image from Docker Hub)
docker compose up -d
docker compose exec web python manage.py create_officer --email officer@example.edu --full-name "Your Name"
```

Open <http://localhost:8000>.

### For Developers: Build from Source

**Clone the repository** to customize or contribute:

```sh
git clone https://github.com/ShayanAgha/Intern-Track.git
cd Intern-Track
cp .env.example .env
```

Edit `.env` and set a unique `DJANGO_SECRET_KEY` and a local-only `POSTGRES_PASSWORD`, then start the stack:

```sh
make up          # builds image from source
make migrate
make seed        # optional: load demo data
```

Open <http://localhost:8000>.

**After making changes** to templates, Python code, or static files:

```sh
docker compose down
docker compose build --no-cache web
docker compose up -d
```

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the complete developer workflow and customization guide.

| Command | Purpose |
|---|---|
| `make up` | Build and start the web, database and Redis services |
| `make migrate` | Apply database migrations |
| `make seed` | Load demo data (see below) |
| `make test` | Run the test suite |
| `make lint` | Run Ruff checks |
| `make logs` | Follow service logs |
| `make down` | Stop the stack (add `-v` to `docker compose down` only if you intend to delete the database and uploaded files) |

**Rebuilding after code changes**

When templates, Python code, or static assets are updated, Docker needs a fresh image to serve the latest changes:

```sh
docker compose down
docker compose build --no-cache web
docker compose up -d
```

The rebuild takes about 2–5 minutes. Omit `--no-cache` for faster rebuilds when only application code changed, but always use it after pulling updates to ensure dependencies are fresh.

Create a placement officer account (the command prompts for a password):

```sh
docker compose exec web python manage.py create_officer --email officer@example.edu --full-name "Placement Officer"
```

## Demo data and walkthrough

`make seed` builds a complete scenario by calling the same service layer the application uses, so audit events, status history and notifications are all genuine. It is safe to re-run: it does nothing if the demo officer already exists. When `DEBUG` is off it requires `--force`, because the demo accounts share a published password.

**All demo accounts use the password `InternTrack#Demo2026`.**

| Role | Email | Notes |
|---|---|---|
| Officer | `officer@demo.interntrack.test` | |
| Employer | `hr@acme.demo.interntrack.test` | Acme Software, approved |
| Employer | `hr@beta.demo.interntrack.test` | Beta Analytics, approved |
| Employer | `hr@gamma.demo.interntrack.test` | Gamma Labs, pending approval |
| Employer | `hr@delta.demo.interntrack.test` | Delta Works, rejected |
| Students | `student01@demo.interntrack.test` to `student12@demo.interntrack.test` | 01-10 complete; 11 has no CV; 12 has an empty profile |

**Suggested five-minute tour**

1. Log in as the officer and open **Dashboard**, **Placement** and **Audit**. Note the `posting_auto_closed` event.
2. Log in as `hr@beta.demo.interntrack.test` and open **Machine Learning Intern**. One position is filled and further selections are refused.
3. Log in as `student01@demo.interntrack.test` and check the selected application, its status history and the unread notifications.
4. With two browsers open (employer and student), change an application's status as the employer and watch the student's toast and bell update without a refresh.

## Local development

Requirements: Python 3.12, PostgreSQL 16 and Redis 7 running locally.

```sh
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux:        source .venv/bin/activate
pip install -r requirements/dev.txt
cp .env.example .env        # then set DJANGO_SETTINGS_MODULE=config.settings.dev and POSTGRES_HOST=localhost
python manage.py migrate
python manage.py runserver
```

`runserver` is served by Daphne (listed in `INSTALLED_APPS`), so WebSockets work in development. Never commit `.env`, secrets, uploaded files or a local database.

## Configuration

Settings are read from environment variables; `.env.example` lists every variable.

| Variable | Purpose | Default |
|---|---|---|
| `DJANGO_SETTINGS_MODULE` | `config.settings.dev`, `.prod` or `.test` | Docker image: `config.settings.prod` |
| `DJANGO_SECRET_KEY` | Django secret key (set a unique value) | insecure development key |
| `DJANGO_DEBUG` | Debug mode in base/dev settings | `1` |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated host names | `localhost,127.0.0.1` |
| `DJANGO_HTTPS` | Enables secure cookies, SSL redirect and HSTS in production settings | `0` |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT` | Database connection | `interntrack`, `interntrack`, none, `localhost`, `5432` |
| `REDIS_URL` | Channels layer | `redis://localhost:6379/0` |
| `CACHE_REDIS_URL` | Shared cache (login lockout), a separate Redis database from Channels | `REDIS_URL` with database `/1` |
| `ALLOWED_STUDENT_EMAIL_DOMAIN` | Optional: restrict student registration to one email domain | empty (any) |
| `STUDENT_ID_REGEX` | Student ID format | `^\d{2}-\d{6}-\d{3}$` (for example `23-123456-045`) |
| `TIME_ZONE` | Application time zone | `Asia/Karachi` |

For a real deployment set `DJANGO_HTTPS=1` behind a TLS-terminating proxy, a strong secret key, and explicit `DJANGO_ALLOWED_HOSTS`. Verify with `python manage.py check --deploy`.

## Tests and code quality

```sh
pytest --cov=apps --cov-fail-under=80
ruff check .
ruff format --check .
```

- The suite runs against **PostgreSQL**. SQLite cannot substitute for the concurrency tests because it has no row-level locks. Test settings use an in-memory channel layer and a local-memory cache, so Redis is not needed for tests.
- At the latest CI run: **205 automated tests, about 97% coverage** of `apps/`, with a hard gate at 80%.
- Tests are organised by concern: unit, integration, permission, boundary, regression, query-count, and **concurrency**. Notable guarantees under test include access control per role and object, deadline boundaries, duplicate-application prevention, snapshot immutability, CV access rules, WebSocket authentication, and selection capacity under parallel requests.
- GitHub Actions (`.github/workflows/ci.yml`) runs lint and the full suite against PostgreSQL 16 and Redis 7 on every push and pull request.
- Commits follow [Conventional Commits](https://www.conventionalcommits.org/), for example `feat(applications): enforce selection capacity with row lock`.

## Real-time notifications

Notifications are saved to the database first and then pushed to the user's open WebSocket after the transaction commits. If a push fails the business action still succeeds, and the notification remains available on the notifications page. The browser client shows a toast and updates the navbar badge; a raw Python client is provided for demonstration.

```sh
pip install -r requirements/dev.txt
export WS_EMAIL=student01@demo.interntrack.test        # PowerShell: $env:WS_EMAIL = "..."
export WS_PASSWORD='InternTrack#Demo2026'              # PowerShell: $env:WS_PASSWORD = "..."
python scripts/ws_client.py --base http://localhost:8000
```

The client logs in over HTTP, connects to `/ws/notifications/` with the session cookie, and prints each notification as JSON. Trigger a status change as the employer to see it arrive. Anonymous connections are refused and every user listens only to their own group.

## Architecture

InternTrack is a layered Django application. **Views** handle HTTP input and presentation. **Services** hold the business rules and are the only code that changes state, so every rule is enforced server-side and every high-impact action is audited. Querysets are always scoped to the acting user.

| Module | Responsibility |
|---|---|
| `apps/accounts` | Email-based custom user, roles, registration, login lockout, role permission decorators |
| `apps/students` | Student profile, skills, versioned CVs, permission-checked CV download |
| `apps/employers` | Company records and the officer approval workflow |
| `apps/postings` | Internship postings, approval and re-approval, search and filtering |
| `apps/applications` | Applications, immutable snapshots, status history, interviews, capacity-safe selection |
| `apps/notifications` | Persisted notifications, Channels consumer, ASGI routing |
| `apps/dashboards` | Role dashboards and the placement summary (aggregate queries) |
| `apps/audit` | Append-only audit log and the officer audit viewer |
| `apps/core` | Shared exceptions, landing page, demo seed command |
| `config` | Settings (`base`, `dev`, `prod`, `test`), URLs, ASGI and WSGI entry points |

Entity-relationship and workflow diagrams are in [`docs/architecture.md`](docs/architecture.md).

## Key business rules

- A student can apply to a posting **once**, across all statuses; withdrawn applications cannot be resubmitted. This is enforced by a database unique constraint.
- A posting is **open** only while it is approved and the deadline has not passed.
- Editing the title, description, work mode, stipend, positions, deadline or skills of an approved posting sends it back for officer re-approval; the owner may still close it at any time.
- Each application stores an **immutable snapshot** of the student's profile and the exact CV version used. Later edits cannot change what the employer reviews.
- **Selected is terminal.** Selections are limited to the posting's number of positions under a PostgreSQL row lock (posting first, then application). When the last position is filled the posting closes automatically.

```mermaid
stateDiagram-v2
    [*] --> SUBMITTED
    SUBMITTED --> UNDER_REVIEW : employer
    SUBMITTED --> REJECTED : employer
    UNDER_REVIEW --> SHORTLISTED : employer
    UNDER_REVIEW --> REJECTED : employer
    SHORTLISTED --> INTERVIEW_SCHEDULED : interview scheduled
    SHORTLISTED --> SELECTED : employer
    SHORTLISTED --> REJECTED : employer
    INTERVIEW_SCHEDULED --> SELECTED : employer
    INTERVIEW_SCHEDULED --> REJECTED : employer
    SUBMITTED --> WITHDRAWN : student
    UNDER_REVIEW --> WITHDRAWN : student
    SHORTLISTED --> WITHDRAWN : student
    INTERVIEW_SCHEDULED --> WITHDRAWN : student
    SELECTED --> [*]
    REJECTED --> [*]
    WITHDRAWN --> [*]
```

## Security

- Passwords hashed with PBKDF2; login lockout after five failures for ten minutes, shared across processes through Redis.
- CSRF protection on every state-changing request; HttpOnly session cookies; clickjacking protection; template auto-escaping of user content.
- Role checks on every page and object-level scoping on every query. Unauthorised attempts are logged and audited.
- CVs are stored outside any public path and served only through a permission-checked view; uploads are validated by PDF signature and size.
- The audit log rejects updates and deletes through the application.
- WebSockets require an authenticated session and a validated origin.
- Production settings are environment-driven (secure cookies, SSL redirect and HSTS when `DJANGO_HTTPS=1`).

The full control list with test evidence is in [`docs/security_checklist.md`](docs/security_checklist.md); known limitations are in [`docs/limitations.md`](docs/limitations.md).

## Project structure

```
.
├── apps/                  Django applications (see Architecture)
├── config/                Settings, URLs, ASGI/WSGI
├── docs/                  Assumptions, architecture, security checklist, limitations
├── requirements/          base.txt and dev.txt
├── scripts/               ws_client.py (raw WebSocket client)
├── static/                Vendored Bootstrap, theme CSS, notification client
├── templates/             Django templates, grouped by app
├── .github/workflows/     CI pipeline
├── Dockerfile
├── docker-compose.yml
├── Makefile
└── manage.py
```

## Publishing to Docker Hub

If you want to publish your own version:

```bash
docker login
docker tag intern-track-web yourusername/interntrack:1.0.0
docker push yourusername/interntrack:1.0.0
```

Then others can deploy with:
```bash
docker pull yourusername/interntrack:1.0.0
```

## Documentation

| Document | Contents |
|---|---|
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | Developer guide for forking, customizing, testing, and contributing |
| [`docs/assumptions.md`](docs/assumptions.md) | Design decisions and working assumptions |
| [`docs/architecture.md`](docs/architecture.md) | Entity-relationship and workflow diagrams |
| [`docs/security_checklist.md`](docs/security_checklist.md) | Security controls mapped to tests |
| [`docs/limitations.md`](docs/limitations.md) | Known limitations and deliberate trade-offs |

## Troubleshooting

- **Port 8000 is busy:** change the published port in `docker-compose.yml` and use that port in the browser.
- **Database is not ready:** check `docker compose ps` and `docker compose logs db`; wait for the health check before running migrations.
- **Pages look unstyled or show old design:** Docker copies source into the image at build time. After pulling updates or changing templates, rebuild with `docker compose down && docker compose build --no-cache web && docker compose up -d`. Static files are collected at image build time and served by WhiteNoise.
- **Cannot log in over plain HTTP in production settings:** keep `DJANGO_HTTPS=0` for local Docker use; set it to `1` only behind HTTPS.
- **WebSocket connection fails:** confirm Redis is healthy and the app is served through Daphne. Persisted notifications remain available after reconnecting.
- **Environment changes are not reflected:** recreate the service with `docker compose up --build -d web`.
- **Need a clean database:** `docker compose down -v` removes the database and uploaded files and is destructive to local demo data.

## Project status

All planned functionality is implemented and covered by automated tests: accounts and permissions, student profiles and versioned CVs, employer approval, postings, applications and review workflow, notifications over WebSockets, dashboards, the audit viewer, demo seeding and security hardening. Remaining work is limited to final documentation and evidence for the course submission.
