#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

if ! command -v docker >/dev/null 2>&1; then
  echo "docker not found; install Docker first"
  exit 1
fi
if ! docker compose version >/dev/null 2>&1; then
  echo "docker compose plugin not available; install docker compose"
  exit 1
fi

if [ ! -f .env ]; then
  if [ -f .env.example ]; then
    echo ".env not found — copying from .env.example"
    cp .env.example .env
    echo "Please edit .env with your secrets, then re-run this script. Current .env created from example."
    exit 0
  else
    echo "No .env or .env.example found — create .env with DB credentials first." >&2
    exit 1
  fi
fi

echo "Starting docker compose (build if necessary)..."
docker compose up -d --build

echo "Services started. Check status with: docker compose ps"
