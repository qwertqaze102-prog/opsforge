from pathlib import Path
import pytest
from opsforge.api import app
from opsforge import db

@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv('OPSFORGE_DB_PATH', str(tmp_path / 'api.db'))
    monkeypatch.setenv('OPSFORGE_API_KEY', 'test-key')
    db.init_db()
    app.config['TESTING'] = True
    with app.test_client() as c:
        yield c

def test_unauthorized(client):
    assert client.get('/api/v1/hosts').status_code == 401

def test_create_host(client):
    r = client.post('/api/v1/hosts', json={'name':'api-01','address':'10.0.0.2','env':'stage','role':'api'}, headers={'X-API-Key':'test-key'})
    assert r.status_code == 201
    assert r.get_json()['name'] == 'api-01'

def test_healthz(client):
    r = client.get('/healthz')
    assert r.status_code == 200
    assert r.get_json()['status'] == 'ok'


def test_metrics_endpoint(client):
    r = client.get('/metrics')
    assert r.status_code == 200
    body = r.get_data(as_text=True)
    assert 'opsforge_hosts_total' in body or 'http_requests' in body


def test_host_validation_and_delete_lifecycle(client):
    headers = {'X-API-Key': 'test-key'}
    bad = client.post('/api/v1/hosts', json={'name': 'only-name'}, headers=headers)
    assert bad.status_code == 400
    assert 'required' in bad.get_json()['error']

    created = client.post(
        '/api/v1/hosts',
        json={'name': 'web-02', 'address': '10.0.0.3', 'env': 'prod', 'role': 'web'},
        headers=headers,
    )
    assert created.status_code == 201
    host_id = created.get_json()['id']

    deleted = client.delete(f'/api/v1/hosts/{host_id}', headers=headers)
    assert deleted.status_code == 200
    assert deleted.get_json()['deleted'] is True

    missing = client.delete(f'/api/v1/hosts/{host_id}', headers=headers)
    assert missing.status_code == 404

    audit_items = client.get('/api/v1/audit', headers=headers).get_json()['items']
    actions = {item['action'] for item in audit_items}
    assert {'host.create', 'host.delete'}.issubset(actions)
