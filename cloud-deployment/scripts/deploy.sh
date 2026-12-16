#!/usr/bin/env bash
set -euo pipefail

if [ ! -f ".env" ]; then
  echo "Missing .env file. Copy .env.example to .env and configure production secrets first."
  exit 1
fi

docker compose -f docker-compose.yml -f cloud-deployment/docker-compose.prod.yml up -d --build
docker compose ps
echo "Deployment complete. Run 'docker compose exec backend python -m app.seed' if initial demo data is needed."
