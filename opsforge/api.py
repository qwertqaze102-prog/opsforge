import json
import logging
import os
from typing import Any

import redis
from flask import Flask, g, jsonify, request

from opsforge import db
from opsforge.logging_conf import setup_logging
from opsforge.metrics import CHECKS_FAILING, HOSTS_TOTAL, HTTP_REQUESTS, JOBS_ENQUEUED, metrics_response
from opsforge.security import require_api_key
from opsforge.templates_ui import UI_HTML

setup_logging(os.environ.get('OPSFORGE_LOG_LEVEL', 'INFO'))
log = logging.getLogger('opsforge.api')
app = Flask(__name__)
REDIS_URL = os.environ.get('REDIS_URL', 'redis://127.0.0.1:6379/0')


def redis_client() -> redis.Redis:
    if 'redis' not in g:
        g.redis = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    return g.redis


@app.before_request
def _before():
    db.init_db()


@app.after_request
def _after(resp):
    try:
        endpoint = request.endpoint or 'unknown'
        HTTP_REQUESTS.labels(request.method, endpoint, str(resp.status_code)).inc()
    except Exception:
        pass
    return resp


def enqueue(job_id: int, job_type: str, payload: dict[str, Any]) -> None:
    redis_client().rpush('opsforge:jobs', json.dumps({'id': job_id, 'type': job_type, 'payload': payload}, ensure_ascii=False))
    JOBS_ENQUEUED.labels(job_type).inc()


@app.get('/')
def ui():
    return UI_HTML


@app.get('/healthz')
def healthz():
    c = db.counts()
    HOSTS_TOTAL.set(c['hosts'])
    CHECKS_FAILING.set(c['failing_checks'])
    return jsonify({'status': 'ok', 'counts': c})


@app.get('/metrics')
def metrics():
    c = db.counts()
    HOSTS_TOTAL.set(c['hosts'])
    CHECKS_FAILING.set(c['failing_checks'])
    body, code, headers = metrics_response()
    return body, code, headers


@app.get('/api/v1/stats')
@require_api_key
def stats():
    return jsonify(db.counts())


@app.get('/api/v1/hosts')
@require_api_key
def hosts_list():
    return jsonify({'items': [h.to_dict() for h in db.list_hosts()]})


@app.post('/api/v1/hosts')
@require_api_key
def hosts_create():
    data = request.get_json(force=True, silent=True) or {}
    for field in ('name', 'address', 'env', 'role'):
        if not data.get(field):
            return jsonify({'error': f'{field} is required'}), 400
    try:
        host = db.create_host(data['name'].strip(), data['address'].strip(), data['env'].strip(), data['role'].strip(), data.get('tags', ''))
    except Exception as e:
        return jsonify({'error': str(e)}), 400
    db.audit('api', 'host.create', host.to_dict())
    return jsonify(host.to_dict()), 201


@app.delete('/api/v1/hosts/<int:host_id>')
@require_api_key
def hosts_delete(host_id: int):
    if not db.delete_host(host_id):
        return jsonify({'error': 'not found'}), 404
    db.audit('api', 'host.delete', {'id': host_id})
    return jsonify({'deleted': True})


@app.post('/api/v1/hosts/<int:host_id>/checks')
@require_api_key
def checks_create(host_id: int):
    if not db.get_host(host_id):
        return jsonify({'error': 'host not found'}), 404
    data = request.get_json(force=True, silent=True) or {}
    url = data.get('url')
    if not url:
        return jsonify({'error': 'url is required'}), 400
    check = db.create_check(host_id, data.get('name') or 'http', url, int(data.get('interval_sec', 60)))
    db.audit('api', 'check.create', check.to_dict())
    return jsonify(check.to_dict()), 201


@app.get('/api/v1/checks')
@require_api_key
def checks_list():
    return jsonify({'items': [c.to_dict() for c in db.list_checks()]})


@app.get('/api/v1/jobs')
@require_api_key
def jobs_list():
    return jsonify({'items': [j.to_dict() for j in db.list_jobs()]})


@app.post('/api/v1/jobs')
@require_api_key
def jobs_create():
    data = request.get_json(force=True, silent=True) or {}
    job_type = data.get('type')
    payload = data.get('payload') or {}
    if not job_type:
        return jsonify({'error': 'type is required'}), 400
    job = db.create_job(job_type, payload)
    try:
        enqueue(job.id, job_type, payload)
    except Exception as e:
        db.update_job(job.id, 'failed', 0, f'enqueue failed: {e}')
        return jsonify({'error': f'enqueue failed: {e}'}), 503
    db.audit('api', 'job.create', {'id': job.id, 'type': job_type})
    return jsonify(job.to_dict()), 202


@app.get('/api/v1/audit')
@require_api_key
def audit_list():
    return jsonify({'items': db.list_audit()})


def main():
    db.init_db()
    host = os.environ.get('OPSFORGE_HOST', '0.0.0.0')
    port = int(os.environ.get('OPSFORGE_PORT', '8080'))
    log.info('starting opsforge api on %s:%s', host, port)
    app.run(host=host, port=port, debug=False)


if __name__ == '__main__':
    main()
