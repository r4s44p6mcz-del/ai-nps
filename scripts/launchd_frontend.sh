#!/usr/bin/env bash
set -euo pipefail

cd /Users/kyrieirving/ai/nps/frontend

export PATH="/Users/kyrieirving/.local/node-v24.14.0/bin:/Users/kyrieirving/ai/nps/frontend/node_modules/.bin:${PATH}"
export VITE_API_BASE_URL="${VITE_API_BASE_URL:-http://127.0.0.1:8000}"

exec npm run dev -- --port 5173
