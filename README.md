# Dockerized Multi-Container Student Management System

A real-world, 4-container web application built to demonstrate practical Docker, Docker Networking, Persistent Volumes, Health Checks, Reverse Proxy routing, and Non-Root Container Security.

---

## Architecture Overview

```text
Host Machine (Browser)
        │
        ▼  http://localhost:8080 (Only exposed port)
┌──────────────────────────────────────────────────────────┐
│  sms-proxy (Nginx Reverse Proxy - port 8080)             │
│  • Routes /      ──► sms-frontend:8080                   │
│  • Routes /api/  ──► sms-backend:5000                    │
└───────────────┬──────────────────────┬───────────────────┘
                │                      │
       (sms_internal_network - Docker Bridge Network)
                │                      │
                ▼                      ▼
┌───────────────────────┐  ┌───────────────────────────────┐
│ sms-frontend          │  │ sms-backend                   │
│ Nginx Alpine (:8080)  │  │ Python Flask + Gunicorn (:5000)│
│ Serves HTML/CSS/JS    │  │ Validates input & runs CRUD   │
└───────────────────────┘  └──────────────┬────────────────┘
                                          │ TCP 3306
                                          ▼
                           ┌───────────────────────────────┐
                           │ sms-database                  │
                           │ MySQL 8.4 (:3306, internal)   │
                           │ Persistent Volume:            │
                           │   sms_mysql_data              │
                           └───────────────────────────────┘
```

### Why Are `frontend` Nginx and `proxy` Nginx Separate?
- **`proxy` (Reverse Proxy):** Acts as the single public entry point (`:8080`), sets security headers, terminates incoming traffic, and routes `/api/*` to Flask and `/*` to the frontend container.
- **`frontend` (Static Asset Server):** Focuses strictly on serving static HTML/CSS/JS files inside the private network. Separating them keeps internal ports hidden and allows the UI and routing layer to evolve independently.

---

## Project Structure

```text
docker-student-management/
├── frontend/
│   ├── .dockerignore
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── index.html
│   ├── style.css
│   └── script.js
├── backend/
│   ├── .dockerignore
│   ├── Dockerfile
│   ├── app.py
│   ├── database.py
│   └── requirements.txt
├── database/
│   └── init.sql
├── proxy/
│   ├── Dockerfile
│   └── nginx.conf
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

---

## Prerequisites

- **Windows:** [Docker Desktop for Windows](https://www.docker.com/products/docker-desktop/) (with WSL 2 backend enabled and running) + Git
- **Ubuntu:** Docker Engine + `docker-compose-plugin` + Git

Verify installation:
```bash
docker --version
docker compose version
git --version
```

---

## Quick Start

1. **Create your `.env` file** (if not already present):
   - Windows (PowerShell):
     ```powershell
     Copy-Item .env.example .env
     ```
   - Ubuntu (Bash):
     ```bash
     cp .env.example .env
     ```
   Update the passwords inside `.env` before running.

2. **Build and start all containers:**
   ```bash
   docker compose up --build -d
   ```

3. **Verify container health:**
   ```bash
   docker compose ps
   ```
   Wait until `sms-database`, `sms-backend`, `sms-frontend`, and `sms-proxy` all report `(healthy)`.

4. **Open the dashboard:**
   Visit `http://localhost:8080` in your browser.

---

## Essential Docker Commands

| Purpose | Command |
| :--- | :--- |
| Build images & start in background | `docker compose up --build -d` |
| Check running containers & health | `docker compose ps` |
| Follow logs for all services | `docker compose logs -f` |
| Follow logs for backend only | `docker compose logs -f backend` |
| Stop containers (keep DB volume) | `docker compose down` |
| Stop containers & **delete** DB data | `docker compose down -v` |
| Check image sizes | `docker compose images` |
| Check live CPU/Memory usage | `docker stats` |

---

## Testing & Troubleshooting Labs (Phase 5 & Phase 6)

Run these commands after starting the stack to demonstrate real DevOps skills:

1. **Verify Container Health Status:**
   ```bash
   docker inspect --format='{{.Name}} -> {{.State.Health.Status}}' sms-database sms-backend sms-frontend sms-proxy
   ```

2. **Verify Network Isolation (Database port is NOT exposed to host):**
   - `docker compose ps` shows ports mapped **only** on `sms-proxy` (`0.0.0.0:8080->8080/tcp`).
   - Test internal DNS resolution from backend to database:
     ```bash
     docker exec sms-backend python -c "import socket; print(socket.gethostbyname('database'))"
     ```

3. **Test Persistent Volume Across Container Removal:**
   - Add a student in the UI (`http://localhost:8080`).
   - Destroy all containers (keeping the named volume):
     ```bash
     docker compose down
     docker compose up -d
     ```
   - Refresh the browser: your added student record is still there because it lives in `sms_mysql_data`.

4. **Test Container Failure & Auto-Restart:**
   - Simulate a backend crash:
     ```bash
     docker kill sms-backend
     docker compose ps
     ```
   - `restart: unless-stopped` brings `sms-backend` back automatically, and Nginx's `resolver 127.0.0.11` re-resolves its new IP.

5. **Test Database Failure & Recovery:**
   - Stop MySQL and watch `/api/health` report degraded status:
     ```bash
     docker compose stop database
     curl -i http://localhost:8080/api/health
     docker compose start database
     ```

6. **Inspect Resource Usage & Image Sizes (Optimization Check):**
   ```bash
   docker images | grep docker-student-management
   docker stats --no-stream
   ```

---

## Security Practices & Known Learning-Project Limitations

### Implemented Security Measures
- **Network Isolation:** Only `sms-proxy` binds a host port (`8080`). `sms-database`, `sms-backend`, and `sms-frontend` communicate solely on `sms_internal_network`.
- **Non-Root Containers:** `sms-backend`, `sms-frontend`, and `sms-proxy` run as dedicated non-root users (`appuser` and `nginx`).
- **No Hardcoded Secrets:** Database credentials live in `.env` (excluded via `.gitignore`) and are injected at runtime via environment variables.
- **Input Validation & Parameterized SQL:** All inputs are validated in `backend/app.py` and executed with parameterized `%s` queries.

### Limitations of This Learning Project
- **No TLS/HTTPS:** Traffic on `localhost:8080` uses plain HTTP. In production, terminate TLS (e.g., Let's Encrypt certificates) at the reverse proxy.
- **No User Authentication:** Anyone who can reach `http://localhost:8080` can add, edit, or delete students. Production apps require auth (JWT/sessions + RBAC).
- **`.env` File Secrets:** Acceptable for local development; production deployments should use Docker Secrets, cloud secret managers, or HashiCorp Vault.

---

## Screenshots Checklist (For GitHub / Portfolio)
- [ ] Dashboard loaded at `http://localhost:8080` showing seeded students & "API & DB Connected" pill
- [ ] Adding a new student with green success toast notification
- [ ] Search bar filtering student records live
- [ ] Editing an existing student record
- [ ] Terminal output of `docker compose ps` showing all 4 containers `(healthy)`
- [ ] Terminal output of `docker volume ls` showing `sms_mysql_data`

---

## How to Explain This Project in a Technical Interview

- **Problem Solved:** Decoupled a 3-tier web app into 4 single-responsibility containers behind one reverse proxy so only one port is exposed externally.
- **Startup Ordering:** `depends_on` with `condition: service_healthy` ensures MySQL accepts queries before Flask starts, backed up by a Python connection-retry loop (`wait_for_db`) inside `backend/database.py`.
- **Image Optimization:** Used `nginx:1.27-alpine` for static/proxy tiers and a **multi-stage `python:3.12-slim` build** for the backend, copying `requirements.txt` before source code to maximize Docker layer cache hits and keep pip/build artifacts out of the runtime image.
- **Data Persistence:** Mounted named volume `sms_mysql_data` to `/var/lib/mysql` so records survive `docker compose down`, while `init.sql` initializes schema idempotently on first boot.
