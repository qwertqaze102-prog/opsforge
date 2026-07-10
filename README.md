# OpsForge

Internal operations platform for infrastructure teams.

OpsForge helps platform and on-call engineers manage host inventory,
health checks, maintenance jobs, and audit history from one service.

## Architecture

```text
Web UI -> Flask API -> SQLite
              |
              +-> Redis queue -> Worker
              +-> /metrics (Prometheus)
```

## Features

- REST API with API-key authentication
- Host inventory CRUD
- HTTP health checks
- Background jobs (Redis + worker, retries)
- Audit log
- Prometheus metrics
- Docker Compose deployment
- Unit and API tests

## Local run

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
mkdir -p data
export OPSFORGE_API_KEY=dev-secret-key
export OPSFORGE_DB_PATH=./data/opsforge.db
python -m opsforge.api
```

Worker (requires Redis):

```bash
docker run -d --name redis -p 6379:6379 redis:7-alpine
export REDIS_URL=redis://127.0.0.1:6379/0
python -m opsforge.worker
```

Open http://127.0.0.1:8080

## Docker Compose

```bash
docker compose up -d --build
curl -H 'X-API-Key: dev-secret-key' http://127.0.0.1:8080/api/v1/hosts
```

## API examples

```bash
curl -s -X POST http://127.0.0.1:8080/api/v1/hosts \\
  -H 'Content-Type: application/json' -H 'X-API-Key: dev-secret-key' \\
  -d '{"name":"web-01","address":"https://example.com","env":"prod","role":"web"}'

curl -s -X POST http://127.0.0.1:8080/api/v1/jobs \\
  -H 'Content-Type: application/json' -H 'X-API-Key: dev-secret-key' \\
  -d '{"type":"health_sweep","payload":{}}'
```

## Tests

```bash
pytest -q
```

## License
MIT
