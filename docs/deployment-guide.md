# WebShield AI — Deployment & Run Guide

## Local Development (Docker Compose)
1. Copy `.env.example` to `.env` and adjust credentials if needed:
   ```bash
   cp .env.example .env
   ```
2. Build and start all 5 services (`db`, `backend`, `frontend`, `gateway`, `log-adapter`):
   ```bash
   docker compose up -d --build
   ```
3. Verify health and access the app at `http://localhost:8080/`:
   - Health check: `http://localhost:8080/api/health`
   - Swagger UI (local dev only when `ENABLE_DOCS=true`): `http://localhost:8080/api/docs`
4. Optional manual re-seed inside the backend container (PostgreSQL is not exposed to the host):
   ```bash
   docker compose exec backend python -m app.seed
   ```
5. Database migrations run automatically before the backend starts. To apply them manually:
   ```bash
   docker compose exec backend alembic upgrade head
   ```
   Existing database volumes are upgraded in place; do not remove the volume for model changes.

## Frontend Standalone Dev (Optional)
```bash
cd application/frontend
npm install
npm run dev
```
`vite.config.js` proxies `/api` to `http://localhost:8080` when the Docker stack is running, and falls back gracefully to Preview Mode if the backend is offline.

## Cloud / Production Deployment
Use `cloud-deployment/docker-compose.prod.yml` to disable public Swagger UI and publish HTTPS on port 8443. Place a valid certificate chain at `cloud-deployment/certs/fullchain.pem` and its private key at `cloud-deployment/certs/privkey.pem` first:
```bash
docker compose -f docker-compose.yml -f cloud-deployment/docker-compose.prod.yml up -d --build
```
Set `TLS_CERT_DIR` to use a different certificate directory and `GATEWAY_TLS_PORT` to change the host port. The production override requires Docker Compose v2.24 or newer for `!override`. Set `METRICS_ALLOW_FROM` to the trusted host/container CIDR that needs `/metrics/nginx`; other sources are denied.
