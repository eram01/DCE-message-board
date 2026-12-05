# DCE Message Board
author: Miroslav Martínek

A minimal message board run as three Docker containers: post a name and a message, see all posts.

```text
browser ──► frontend (Nginx, :8080) ──/api/──► backend (Flask) ──► db (PostgreSQL) ──► volume db-data
```

Only the frontend is published to the host (port 8080). The backend and database are reachable only
inside the Compose network.

## Run

Only Docker is required. No `.env` file is needed; the database credentials have defaults in
`docker-compose.yml`. To change them, copy `.env.example` to `.env` and edit it.

**Option A: plain Docker**

```sh
docker compose up --build
```

**Option B: VS Code dev container**

Open the folder in VS Code (with the Dev Containers extension) and run
**Dev Containers: Reopen in Container**. The whole stack starts exactly as in option A, and VS Code
attaches to the backend container. After changing code, run **Dev Containers: Rebuild Container**.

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

## Run on Kubernetes (minikube)

Stage 2 runs the same three images on a local minikube cluster. The Kubernetes files are in `k8s/`,
tied together by `kustomization.yaml` in the repo root. The app code, Dockerfiles and compose setup
are unchanged.

```text
browser ──► Ingress (127.0.0.1) ──► frontend Service ──► frontend pods ×2 (Nginx)
                                     ──/api/──► backend Service ──► backend pods ×2 (Flask)
                                     ──► db Service ──► db-0 (PostgreSQL, StatefulSet) ──► PVC db-data-db-0
```

Only the Ingress is reachable from the host; the `frontend`, `backend` and `db` Services are
`ClusterIP` (cluster-internal), and keep the compose service names, so `nginx.conf` and
`DATABASE_URL` work unchanged.

**Prerequisites:** Docker Desktop (it includes `kubectl`) and minikube: `winget install Kubernetes.minikube`.
Leave Docker Desktop's own Kubernetes switched off.

Run in PowerShell from the repo root:

```powershell
# 1. Start the cluster and enable the Ingress controller (first time only for the addon)
minikube start --driver=docker
minikube addons enable ingress

# 2. Build both images inside minikube (no registry needed)
minikube image build -t messageboard-backend:1.0 .\backend
minikube image build -t messageboard-frontend:1.0 .\frontend

# 3. Deploy everything
kubectl apply -k .
kubectl -n messageboard get pods -w     # wait until all 5 pods are Running and 1/1 Ready (Ctrl+C)

# 4. In a second terminal, leave this running (it may ask for admin rights for port 80)
minikube tunnel
```

Then open <http://127.0.0.1/>. Without the tunnel, `kubectl -n messageboard port-forward svc/frontend 8080:80`
serves the app on <http://localhost:8080>.

After changing code, rebuild the image (same command) and run
`kubectl -n messageboard rollout restart deployment/backend` (or `frontend`).

**Stop / clean up:** `kubectl delete -k .` removes the app but keeps the data volume;
`kubectl delete namespace messageboard` removes everything including the messages;
`minikube stop` stops the cluster (data is kept).

### Verify on Kubernetes

| Check | Command / action | Expected |
| --- | --- | --- |
| All pods up | `kubectl -n messageboard get pods` | `db-0`, 2× `backend`, 2× `frontend`, all `Running`, `1/1` |
| Services internal | `kubectl -n messageboard get svc` | all three `ClusterIP` |
| Volume | `kubectl -n messageboard get pvc` | `db-data-db-0` is `Bound` |
| Seed data | open <http://127.0.0.1/> (tunnel running) | "Hello from PostgreSQL!" is listed |
| Posting | submit the form | message appears without a page reload |
| Health | `curl.exe http://127.0.0.1/api/health` | `{"db":"ok","status":"ok"}` |
| Self-healing | `kubectl -n messageboard delete pod -l app=backend` | new pods start, the page keeps working |
| Persistence | post, then `kubectl -n messageboard delete pod db-0` | `db-0` comes back, messages still there |
| Persistence across restarts | `minikube stop`, `minikube start`, tunnel again | messages still there |
| Readiness gating | `kubectl -n messageboard scale statefulset db --replicas=0` | backend pods go `0/1`; scale back to `1` and they recover |
| Reset | `kubectl delete namespace messageboard`, then `kubectl apply -k .` | only the seed message |
| Scaling | `kubectl -n messageboard scale deploy/backend --replicas=3` | 3 backend pods Ready |

To change the database password, see the comment in `k8s/config.yaml`.

## Layout

| Path | Contents |
| --- | --- |
| `docker-compose.yml` | the three services, healthcheck, named volume |
| `db/init.sql` | creates the `messages` table and seed row (first start only) |
| `backend/` | Flask API (`app.py`), served by gunicorn |
| `frontend/` | Nginx config, `index.html`, `app.js` |
| `.devcontainer/` | VS Code dev container config and dev-only compose overrides |
| `kustomization.yaml` | Kubernetes entry point (`kubectl apply -k .`): namespace, resource list, `db-init` ConfigMap from `db/init.sql` |
| `k8s/` | Kubernetes manifests: namespace, config + secret, db StatefulSet, backend and frontend Deployments, Services, Ingress |
