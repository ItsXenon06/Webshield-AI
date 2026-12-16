# WebShield AI (v0.2)

Dual-layer web security platform protecting a university course registration portal (`http://localhost:8080`) using **Nginx + ModSecurity v3 (OWASP CRS 4.31.0)** at the edge and a **FastAPI Behavioral Risk Engine** with **PostgreSQL** persistence.

## Architecture
- **gateway** (`:8080` public): Nginx reverse proxy, OWASP CRS 4.31.0 WAF, `limit_req` (`120r/m`, `burst=45 nodelay`), blocks external `/internal/*`.
- **log-adapter**: Tails ModSecurity JSON audit logs and Nginx `429` logs and forwards normalized events to `http://backend:8000/internal/events` (`X-Gateway-Key`).
- **frontend** (`:80` internal): React 19 + Vite + Tailwind CSS UI (Landing Topology, Student Course Portal, Student Security Center, Admin SOC Dashboard, Attack Simulator).
- **backend** (`:8000` internal): FastAPI REST API v0.2, HS256 JWT with server-side session revocation, behavioral bot scoring (`0–100`), persistent policy and rate/bot windows. Alembic applies versioned schema migrations before the API starts.
- **db** (`:5432` internal): PostgreSQL 16 (schema changes versioned with Alembic; SQLAlchemy models define application tables).

## Quick Start
```bash
cp .env.example .env
docker compose up -d --build
```
Open `http://localhost:8080/` (demo accounts: `sv001` / `Student@123`, `admin` / `Admin@123`). The backend records successful public API requests and replaces a generic allowed record when the same request produces a security decision.

See [docs/api-contract.md](docs/api-contract.md), [docs/architecture.md](docs/architecture.md), and [docs/deployment-guide.md](docs/deployment-guide.md) for full details.
