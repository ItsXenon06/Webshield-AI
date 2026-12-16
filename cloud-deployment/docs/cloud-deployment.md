# WebShield AI — Cloud Deployment Guide

## 1. Prerequisites
- Ubuntu 22.04 / 24.04 VM with Docker Engine and Docker Compose v2.
- Domain name pointing to the VM public IP (optional, recommended for HTTPS).
- Firewall allowing inbound `80`/`443` (or `8080` for staging); keep `5432` and `8000` closed to the internet.

## 2. Production Configuration
1. Copy `.env.example` to `.env` and replace `POSTGRES_PASSWORD`, `SECRET_KEY`, and `GATEWAY_KEY` with strong random values.
2. Set `SERVER_NAME` to the hostname covered by your TLS certificate and set `TLS_CERT_DIR` if you are not using `cloud-deployment/certs`.
3. Disable public Swagger/OpenAPI docs in production (`ENABLE_DOCS=false` is enforced automatically by `cloud-deployment/docker-compose.prod.yml`).
4. Start the stack:
   ```bash
   bash cloud-deployment/scripts/deploy.sh
   ```
5. Seed initial accounts/courses once (if needed):
   ```bash
   docker compose exec backend python -m app.seed
   ```

## 3. HTTPS at the Gateway
The production Compose override publishes only the Gateway's TLS listener on host port `8443` (override with `GATEWAY_TLS_PORT`). Before starting it, provide a certificate chain and private key:

```text
cloud-deployment/certs/fullchain.pem
cloud-deployment/certs/privkey.pem
```

Set `TLS_CERT_DIR` if the certificate directory is elsewhere. The Gateway accepts TLS 1.2 and TLS 1.3. Keep private keys out of Git and restrict their host filesystem permissions. The dev Compose stack remains HTTP on port 8080.
