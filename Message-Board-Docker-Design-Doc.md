# Message Board — Docker Design Doc

Oct 16, 2026 · @Miroslav

## Overview and goals

A minimal message board where visitors post a name and a message and see all posts, built as three containers started with one `docker compose up`. The assignment grades the containerization, so the app stays deliberately small; its only job is to prove that the frontend, backend and database are wired together correctly.

**Development environment.** Development happens in VS Code with the Dev Containers extension. Opening the repo in the dev container starts the same Compose stack and attaches VS Code to the `backend` container, so Python tooling runs against the real Postgres. The dev container is a convenience layer only: `docker compose up --build` from a plain terminal must keep working without VS Code.

**Goals**

- Three services, each in its own container: frontend (Nginx), backend (Flask), database (PostgreSQL).
- The whole stack starts with `docker compose up --build` and needs no manual setup steps.
- The page on `http://localhost:8080` shows messages read from the database through the backend.
- Posted messages survive `docker compose down` and `up` again, via a named volume.

**Non-goals**

- Authentication, editing or deleting messages, pagination, styling beyond the basics.
- Production hardening (TLS, scaling, CI/CD).

## Architecture

The browser talks only to Nginx on port 8080; everything else stays on the internal Compose network and is addressed by service name.

&#91;embedded content: container architecture · 3 services, 1 volume\]

A request flows browser → `frontend` (static files, or `/api/` proxied) → `backend` → `db`. Postgres writes to the `db-data` volume, so messages outlive the containers.

## Services

| Service | Image / base | Role | Port | Exposed to host |
| --- | --- | --- | --- | --- |
| `frontend` | `nginx:alpine` | Serves `index.html` + `app.js`; proxies `/api/` to the backend | 80 | Yes, as `8080:80` |
| `backend` | `python:3.12-slim` | Flask REST API, talks to Postgres via `psycopg` | 5000 | No |
| `db` | `postgres:16-alpine` | Stores messages in a named volume | 5432 | No |

**Frontend.** One static `index.html` with a form (name, message) and a list. `app.js` calls `GET /api/messages` on load and `POST /api/messages` on submit, using relative URLs. `nginx.conf` serves the static files and has `location /api/ { proxy_pass http://backend:5000; }`, so the browser only ever talks to one origin and CORS never comes up.

**Backend.** A single `app.py` with Flask and `psycopg[binary]`, run by `gunicorn` (`gunicorn -b 0.0.0.0:5000 app:app`). It reads its connection string from the `DATABASE_URL` environment variable. Opening a new connection per request is fine at this scale; no ORM.

**Database.** Official Postgres image configured by `POSTGRES_USER`, `POSTGRES_PASSWORD` and `POSTGRES_DB`. `db/init.sql` is mounted into `/docker-entrypoint-initdb.d/` and creates the table on the first start of an empty volume. Data lives in the named volume `db-data`.

## Data model and API

One table, three endpoints.

```sql
CREATE TABLE IF NOT EXISTS messages (
    id         SERIAL PRIMARY KEY,
    author     VARCHAR(50)  NOT NULL,
    body       VARCHAR(500) NOT NULL,
    created_at TIMESTAMPTZ  NOT NULL DEFAULT now()
);

INSERT INTO messages (author, body) VALUES ('System', 'Hello from PostgreSQL!');
```

The seed row means the page shows something on the very first start, which proves the frontend to backend to database path before anyone posts.

| Method | Path (backend) | Request body | Response |
| --- | --- | --- | --- |
| `GET` | `/api/health` | none | `200 {"status":"ok","db":"ok"}` after a `SELECT 1`; `503` if the DB is unreachable |
| `GET` | `/api/messages` | none | `200` JSON array, newest first: `[{"id","author","body","created_at"}]` |
| `POST` | `/api/messages` | `{"author":"…","body":"…"}` | `201` with the created message; `400` if either field is empty or too long |

Nginx forwards `/api/…` unchanged, so Flask routes include the `/api` prefix.

## Project structure and Compose

```text
DCE-message-board/
├── .devcontainer/
│   ├── devcontainer.json       # VS Code Dev Containers config
│   └── docker-compose.dev.yml  # dev-only overrides for backend
├── docker-compose.yml
├── .env.example          # copied to .env; .env is git-ignored
├── README.md             # how to run and verify
├── frontend/
│   ├── Dockerfile        # FROM nginx:alpine, copies html + conf
│   ├── nginx.conf
│   └── html/
│       ├── index.html
│       └── app.js
├── backend/
│   ├── Dockerfile        # FROM python:3.12-slim, pip install, gunicorn
│   ├── requirements.txt  # flask, psycopg[binary], gunicorn
│   └── app.py
└── db/
    └── init.sql
```

**Compose requirements**

- `db` has a healthcheck (`pg_isready -U $POSTGRES_USER`); `backend` uses `depends_on: db: condition: service_healthy` so it never starts against a database that isn't ready.
- `frontend` depends on `backend`. Only `frontend` publishes a port (`8080:80`); `backend` and `db` are reachable only on the Compose network, by service name.
- Credentials come from `.env` (`POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`); the backend's `DATABASE_URL` is built from them in the compose file, with host `db`.
- Named volume `db-data` mounted at `/var/lib/postgresql/data`.
- `restart: unless-stopped` on all three services.
- Backend Dockerfile copies `requirements.txt` and installs it before copying the code, so code changes reuse the cached dependency layer.

**Dev container requirements**

- `devcontainer.json` sets `dockerComposeFile` to `["../docker-compose.yml", "docker-compose.dev.yml"]`, `service: "backend"`, `runServices` to all three services, and `workspaceFolder: "/workspace"`.
- `docker-compose.dev.yml` only overrides `backend`: bind-mounts the repo at `/workspace` and runs `sleep infinity`, so the developer starts Flask by hand (`flask --app backend/app.py run --host 0.0.0.0 --port 5000 --debug`) and gets auto-reload.
- Recommended extensions in `customizations.vscode.extensions`: `ms-python.python`, `ms-python.vscode-pylance`, `ms-azuretools.vscode-docker`.
- `postCreateCommand` installs `backend/requirements.txt`, so the editor's interpreter matches the container.
- The base `docker-compose.yml` stays free of dev-only settings; nothing in `.devcontainer/` is needed for grading.

## Acceptance criteria and handoff

The build is done when every check below passes on a clean machine with only Docker installed.

- [ ] `docker compose up --build` starts all three containers with no manual steps.
- [ ] `docker compose ps` shows `db` as healthy and all services running.
- [ ] `http://localhost:8080` shows the seed message "Hello from PostgreSQL!".
- [ ] Posting a message through the form makes it appear in the list without a full reload.
- [ ] `curl localhost:8080/api/health` returns `{"status":"ok","db":"ok"}`.
- [ ] After `docker compose down` and `up` again, posted messages are still there.
- [ ] After `docker compose down -v`, the board is back to the seed message only.
- [ ] Ports 5000 and 5432 are not reachable from the host.

**Notes for the implementing Claude**

1. Keep it minimal: plain HTML and vanilla JS, no build tools, no ORM, no frontend framework. The grader cares about the Docker setup, not the app.
2. Build in the order db, backend, frontend, and verify each layer (`psql` in the db container, `curl` from inside the backend) before adding the next.
3. Escape message text in the frontend (use `textContent`, not `innerHTML`).
4. Write a short `README.md` with the run commands and the checks above, so the architecture is easy to demonstrate.
5. Ask the user before adding anything outside this scope.
