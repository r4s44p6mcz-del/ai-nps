#!/usr/bin/env bash
set -euo pipefail

cd /Users/kyrieirving/ai/nps

export PYTHONPATH=/Users/kyrieirving/ai/nps/src
export DEFAULT_LLM_PROVIDER="${DEFAULT_LLM_PROVIDER:-fake}"
export DEEPSEEK_API_KEY="${DEEPSEEK_API_KEY:-}"

exec /Users/kyrieirving/.base-env/bin/python \
  -m uvicorn nps_platform.api.app:app \
  --host 127.0.0.1 \
  --port 8000
