from prometheus_client import Counter, Gauge, generate_latest, CONTENT_TYPE_LATEST

HTTP_REQUESTS = Counter('opsforge_http_requests_total', 'HTTP requests', ['method', 'endpoint', 'status'])
JOBS_ENQUEUED = Counter('opsforge_jobs_enqueued_total', 'Jobs enqueued', ['type'])
JOBS_PROCESSED = Counter('opsforge_jobs_processed_total', 'Jobs processed', ['type', 'status'])
HOSTS_TOTAL = Gauge('opsforge_hosts_total', 'Hosts in inventory')
CHECKS_FAILING = Gauge('opsforge_checks_failing', 'Failing health checks')


def metrics_response():
    return generate_latest(), 200, {'Content-Type': CONTENT_TYPE_LATEST}
