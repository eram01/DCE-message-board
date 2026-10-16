# DCE Message Board

A minimal message board run as three Docker containers: post a name and a message, see all posts.

```text
browser ──► frontend (Nginx, :8080) ──/api/──► backend (Flask) ──► db (PostgreSQL) ──► volume db-data
```

Only the frontend is published to the host (port 8080). The backend and database are reachable only
inside the Compose network. Details are in [the design doc](Message-Board-Docker-Design-Doc.md).

## Run

Only Docker is required. No `.env` file is needed; the database credentials have defaults in
`docker-compose.yml`. To change them, copy `.env.example` to `.env` and edit it.

**Option A: plain Docker**

```sh
docker compose up --build
```

**Option B: VS Code dev container**

Open the folder in VS Code (with the Dev Containers extension) and run
**Dev Containers: Reopen in Container**. The whole stack starts, and Flask runs automatically with
auto-reload. Flask's output: `docker compose logs -f backend`.

Then open <http://localhost:8080>.

## Verify

On Windows PowerShell, use `curl.exe` instead of `curl`.

| Check | Command / action | Expected |
| --- | --- | --- |
| All services up | `docker compose ps` | `db` healthy, all three running |
| Seed data | open <http://localhost:8080> | "Hello from PostgreSQL!" is listed |
| Posting | submit the form | message appears without a page reload |
| Health | `curl localhost:8080/api/health` | `{"db":"ok","status":"ok"}` |
| Persistence | `docker compose down`, then `up` again | posted messages are still there |
| Reset | `docker compose down -v`, then `up` again | only the seed message remains |
| Internal ports | `curl -m 3 localhost:5000` and `curl -m 3 localhost:5432` | both fail to connect |

## Layout

| Path | Contents |
| --- | --- |
| `docker-compose.yml` | the three services, healthcheck, named volume |
| `db/init.sql` | creates the `messages` table and seed row (first start only) |
| `backend/` | Flask API (`app.py`), served by gunicorn |
| `frontend/` | Nginx config, `index.html`, `app.js` |
| `.devcontainer/` | VS Code dev container config and dev-only compose overrides |
