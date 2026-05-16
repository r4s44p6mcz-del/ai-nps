# AI Native NPS Platform

This repository contains the first vertical slice of the NPS questionnaire management and analysis platform.

## Local setup

```bash
cd /Users/yr/ai/nps
uv venv "$HOME/.base-env"
source "$HOME/.base-env/bin/activate"
uv pip install -e ".[dev]"
pytest -q
```

## PostgreSQL

Set `DATABASE_URL` before running migrations or imports:

```bash
export DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/nps"
```

## Phase 1 vertical slice

### Backend

```bash
cd /Users/yr/ai/nps
source "$HOME/.base-env/bin/activate"
export DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/nps"
alembic upgrade head
nps serve --host 127.0.0.1 --port 8000
```

The backend test checkpoint can be run without a live database:

```bash
cd /Users/yr/ai/nps
source "$HOME/.base-env/bin/activate"
PYTHONPATH=src pytest -q
```

### Frontend

```bash
cd /Users/yr/ai/nps/frontend
npm install
npm run dev -- --port 5173
```

Open `http://127.0.0.1:5173`.

If the local npm cache has stale or incompatible artifacts, use a temporary cache path for install commands:

```bash
cd /Users/yr/ai/nps/frontend
npm install --cache /tmp/nps_npm_cache
```

The frontend build checkpoint is:

```bash
cd /Users/yr/ai/nps/frontend
npm run build
```

### Offline dbt

dbt is an offline validation and mart project. To parse it without writing generated `target/` or `logs/` directories into the repository, copy the example profile into `/tmp` and point dbt outputs there:

```bash
rm -rf /tmp/nps_dbt_profiles /tmp/nps_dbt_target /tmp/nps_dbt_logs
mkdir -p /tmp/nps_dbt_profiles
cp /Users/yr/ai/nps/dbt_nps/profiles.example.yml /tmp/nps_dbt_profiles/profiles.yml
source "$HOME/.base-env/bin/activate"
cd /Users/yr/ai/nps/dbt_nps
dbt parse \
  --profiles-dir /tmp/nps_dbt_profiles \
  --target-path /tmp/nps_dbt_target \
  --log-path /tmp/nps_dbt_logs
```
