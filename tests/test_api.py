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
