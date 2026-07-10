import json
import logging
import os
import time
from typing import Any

import redis
import requests

from opsforge import db
from opsforge.logging_conf import setup_logging
from opsforge.metrics import JOBS_PROCESSED

setup_logging(os.environ.get('OPSFORGE_LOG_LEVEL', 'INFO'))
log = logging.getLogger('opsforge.worker')
REDIS_URL = os.environ.get('REDIS_URL', 'redis://127.0.0.1:6379/0')
QUEUE = 'opsforge:jobs'
MAX_ATTEMPTS = int(os.environ.get('OPSFORGE_JOB_MAX_ATTEMPTS', '3'))


def process_healthcheck(payload: dict[str, Any]) -> str:
    check_id = payload.get('check_id')
    checks = db.list_checks()
    if check_id:
        checks = [c for c in checks if c.id == int(check_id)]
    results = []
    for c in checks:
        try:
            resp = requests.get(c.url, timeout=5)
            ok = 200 <= resp.status_code < 400
            db.update_check_status(c.id, 'ok' if ok else 'fail', None if ok else f'HTTP {resp.status_code}')
            results.append({'check_id': c.id, 'status': 'ok' if ok else 'fail', 'code': resp.status_code})
        except Exception as e:
            db.update_check_status(c.id, 'fail', str(e))
            results.append({'check_id': c.id, 'status': 'fail', 'error': str(e)})
    return json.dumps({'checked': len(results), 'results': results}, ensure_ascii=False)


def process_health_sweep(_: dict[str, Any]) -> str:
    return process_healthcheck({})


HANDLERS = {
    'healthcheck': process_healthcheck,
    'health_sweep': process_health_sweep,
}


def handle(message: dict[str, Any]) -> None:
    job_id = int(message['id'])
    job_type = message['type']
    payload = message.get('payload') or {}
    job = db.get_job(job_id)
    if not job:
        log.warning('job %s missing', job_id)
        return
    attempts = job.attempts + 1
    db.update_job(job_id, 'running', attempts, None)
    handler = HANDLERS.get(job_type)
    if not handler:
        db.update_job(job_id, 'failed', attempts, f'unknown job type: {job_type}')
        JOBS_PROCESSED.labels(job_type, 'failed').inc()
        return
    try:
        result = handler(payload)
        db.update_job(job_id, 'succeeded', attempts, result)
        JOBS_PROCESSED.labels(job_type, 'succeeded').inc()
        db.audit('worker', 'job.succeeded', {'id': job_id, 'type': job_type})
        log.info('job %s succeeded', job_id)
    except Exception as e:
        status = 'queued' if attempts < MAX_ATTEMPTS else 'failed'
        db.update_job(job_id, status, attempts, str(e))
        JOBS_PROCESSED.labels(job_type, status).inc()
        log.exception('job %s failed attempt=%s', job_id, attempts)
        if status == 'queued':
            time.sleep(min(2 ** attempts, 10))
            redis.Redis.from_url(REDIS_URL, decode_responses=True).rpush(QUEUE, json.dumps(message))


def main() -> None:
    db.init_db()
    r = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    log.info('worker started queue=%s', QUEUE)
    while True:
        item = r.blpop(QUEUE, timeout=5)
        if not item:
            continue
        _, raw = item
        try:
            message = json.loads(raw)
        except json.JSONDecodeError:
            log.error('invalid message: %s', raw)
            continue
        handle(message)


if __name__ == '__main__':
    main()
