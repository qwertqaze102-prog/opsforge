from pathlib import Path
import pytest
from opsforge import db

@pytest.fixture(autouse=True)
def tmp_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv('OPSFORGE_DB_PATH', str(tmp_path / 'test.db'))
    db.init_db()
    yield

def test_host_crud():
    h = db.create_host('web-01', '10.0.0.1', 'prod', 'web')
    assert h.name == 'web-01'
    assert len(db.list_hosts()) == 1
    assert db.delete_host(h.id) is True

def test_job_lifecycle():
    j = db.create_job('health_sweep', {})
    assert j.status == 'queued'
    db.update_job(j.id, 'succeeded', 1, '{"ok":true}')
    assert db.get_job(j.id).status == 'succeeded'
