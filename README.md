# OpsForge

[![ci](https://github.com/qwertqaze102-prog/opsforge/actions/workflows/ci.yml/badge.svg)](https://github.com/qwertqaze102-prog/opsforge/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-10b981?style=flat-square)](./LICENSE)
![Python 3.12](https://img.shields.io/badge/Python-3.12-38bdf8?style=flat-square)

Internal operations platform for infrastructure teams. Manage host inventory, HTTP health checks, maintenance jobs, audit history, and Prometheus metrics from a single service.

![OpsForge architecture](assets/architecture.svg)

## Architecture

```mermaid
flowchart LR
    UI["Web UI / curl"] --> API["Flask API (:8080)<br/>X-API-Key auth"]
    API --> DB[("SQLite<br/>inventory + audit")]
    API --> Q["Redis Queue"]
    Q --> W["Background Worker<br/>retries + health_sweep"]
    API --> M["/metrics<br/>Prometheus"]
```

## Features

- REST API with `X-API-Key` authentication
- Host inventory CRUD (`name`, `address`, `env`, `role`)
- On-demand and scheduled HTTP health checks
- Background jobs backed by Redis + worker with retry logic
- Audit log for operational changes
- Prometheus metrics endpoint (`/metrics`)
- Docker Compose deployment + `pytest` suite

## Configuration

| Variable | Description | Example |
| :--- | :--- | :--- |
| `OPSFORGE_API_KEY` | Shared secret for `X-API-Key` auth | `dev-secret-key` |
| `OPSFORGE_DB_PATH` | SQLite database file path | `./data/opsforge.db` |
| `REDIS_URL` | Redis connection string for the worker | `redis://127.0.0.1:6379/0` |

## Local run

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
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

Open `http://127.0.0.1:8080`.

## Docker Compose

```bash
docker compose up -d --build
curl -H 'X-API-Key: dev-secret-key' http://127.0.0.1:8080/api/v1/hosts
```

## Container images & signature verification

Release builds publish multi-arch images (`linux/amd64`, `linux/arm64`) for `opsforge-api` and `opsforge-worker` to GHCR signed with keyless Sigstore `cosign`:

```bash
cosign verify ghcr.io/qwertqaze102-prog/opsforge-api:v1.0.0 \
  --certificate-identity-regexp='^https://github\.com/qwertqaze102-prog/opsforge/' \
  --certificate-oidc-issuer='https://token.actions.githubusercontent.com'
```

## API examples

```bash
curl -s -X POST http://127.0.0.1:8080/api/v1/hosts \
  -H 'Content-Type: application/json' -H 'X-API-Key: dev-secret-key' \
  -d '{"name":"web-01","address":"https://example.com","env":"prod","role":"web"}'

curl -s -X POST http://127.0.0.1:8080/api/v1/jobs \
  -H 'Content-Type: application/json' -H 'X-API-Key: dev-secret-key' \
  -d '{"type":"health_sweep","payload":{}}'
```

## Tests

```bash
pytest -q
```

## Related

Part of the **[devops-portfolio-hub](https://github.com/qwertqaze102-prog/devops-portfolio-hub)** engineering suite.

## License

[MIT](./LICENSE)
