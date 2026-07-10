import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Optional

from opsforge.models import HealthCheck, Host, Job

SCHEMA = '''
CREATE TABLE IF NOT EXISTS hosts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL UNIQUE,
  address TEXT NOT NULL,
  env TEXT NOT NULL,
  role TEXT NOT NULL,
  tags TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS health_checks (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  host_id INTEGER NOT NULL,
  name TEXT NOT NULL,
  url TEXT NOT NULL,
  interval_sec INTEGER NOT NULL DEFAULT 60,
  last_status TEXT NOT NULL DEFAULT 'unknown',
  last_checked_at TEXT,
  last_error TEXT,
  FOREIGN KEY(host_id) REFERENCES hosts(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS jobs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  type TEXT NOT NULL,
  payload TEXT NOT NULL,
  status TEXT NOT NULL,
  attempts INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  result TEXT
);
CREATE TABLE IF NOT EXISTS audit_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  actor TEXT NOT NULL,
  action TEXT NOT NULL,
  details TEXT NOT NULL,
  created_at TEXT NOT NULL
);
'''


def db_path() -> str:
    return os.environ.get('OPSFORGE_DB_PATH', './data/opsforge.db')


def utcnow() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    path = Path(db_path())
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)


def audit(actor: str, action: str, details: dict[str, Any]) -> None:
    with connect() as conn:
        conn.execute(
            'INSERT INTO audit_log(actor, action, details, created_at) VALUES (?,?,?,?)',
            (actor, action, json.dumps(details, ensure_ascii=False), utcnow()),
        )


def create_host(name: str, address: str, env: str, role: str, tags: str = '') -> Host:
    with connect() as conn:
        cur = conn.execute(
            'INSERT INTO hosts(name, address, env, role, tags, created_at) VALUES (?,?,?,?,?,?)',
            (name, address, env, role, tags, utcnow()),
        )
        row = conn.execute('SELECT * FROM hosts WHERE id=?', (cur.lastrowid,)).fetchone()
        return Host(**dict(row))


def list_hosts() -> list[Host]:
    with connect() as conn:
        rows = conn.execute('SELECT * FROM hosts ORDER BY id DESC').fetchall()
        return [Host(**dict(r)) for r in rows]


def get_host(host_id: int) -> Optional[Host]:
    with connect() as conn:
        row = conn.execute('SELECT * FROM hosts WHERE id=?', (host_id,)).fetchone()
        return Host(**dict(row)) if row else None


def delete_host(host_id: int) -> bool:
    with connect() as conn:
        cur = conn.execute('DELETE FROM hosts WHERE id=?', (host_id,))
        return cur.rowcount > 0


def create_check(host_id: int, name: str, url: str, interval_sec: int = 60) -> HealthCheck:
    with connect() as conn:
        cur = conn.execute(
            'INSERT INTO health_checks(host_id, name, url, interval_sec, last_status) VALUES (?,?,?,?,\'unknown\')',
            (host_id, name, url, interval_sec),
        )
        row = conn.execute('SELECT * FROM health_checks WHERE id=?', (cur.lastrowid,)).fetchone()
        return HealthCheck(**dict(row))


def list_checks() -> list[HealthCheck]:
    with connect() as conn:
        rows = conn.execute('SELECT * FROM health_checks ORDER BY id DESC').fetchall()
        return [HealthCheck(**dict(r)) for r in rows]


def update_check_status(check_id: int, status: str, error: Optional[str]) -> None:
    with connect() as conn:
        conn.execute(
            'UPDATE health_checks SET last_status=?, last_checked_at=?, last_error=? WHERE id=?',
            (status, utcnow(), error, check_id),
        )


def create_job(job_type: str, payload: dict[str, Any]) -> Job:
    now = utcnow()
    with connect() as conn:
        cur = conn.execute(
            'INSERT INTO jobs(type, payload, status, attempts, created_at, updated_at) VALUES (?,?,\'queued\',0,?,?)',
            (job_type, json.dumps(payload, ensure_ascii=False), now, now),
        )
        row = conn.execute('SELECT * FROM jobs WHERE id=?', (cur.lastrowid,)).fetchone()
        return Job(**dict(row))


def list_jobs(limit: int = 50) -> list[Job]:
    with connect() as conn:
        rows = conn.execute('SELECT * FROM jobs ORDER BY id DESC LIMIT ?', (limit,)).fetchall()
        return [Job(**dict(r)) for r in rows]


def get_job(job_id: int) -> Optional[Job]:
    with connect() as conn:
        row = conn.execute('SELECT * FROM jobs WHERE id=?', (job_id,)).fetchone()
        return Job(**dict(row)) if row else None


def update_job(job_id: int, status: str, attempts: int, result: Optional[str]) -> None:
    with connect() as conn:
        conn.execute(
            'UPDATE jobs SET status=?, attempts=?, result=?, updated_at=? WHERE id=?',
            (status, attempts, result, utcnow(), job_id),
        )


def list_audit(limit: int = 100) -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute('SELECT * FROM audit_log ORDER BY id DESC LIMIT ?', (limit,)).fetchall()
        return [dict(r) for r in rows]


def counts() -> dict[str, int]:
    with connect() as conn:
        hosts = conn.execute('SELECT COUNT(*) AS c FROM hosts').fetchone()['c']
        failing = conn.execute("SELECT COUNT(*) AS c FROM health_checks WHERE last_status='fail'").fetchone()['c']
        jobs_q = conn.execute("SELECT COUNT(*) AS c FROM jobs WHERE status IN ('queued','running')").fetchone()['c']
        return {'hosts': hosts, 'failing_checks': failing, 'active_jobs': jobs_q}
