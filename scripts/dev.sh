#!/usr/bin/env bash
# Execução local em um só processo: compila o frontend e serve tudo em http://localhost:8000
set -euo pipefail
cd "$(dirname "$0")/.."
npm --prefix frontend run build
exec python3 -m uvicorn app.main:app --app-dir backend --port "${PORT:-8000}"
