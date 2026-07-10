from dataclasses import dataclass, asdict
from typing import Any, Optional


@dataclass
class Host:
    id: int
    name: str
    address: str
    env: str
    role: str
    tags: str
    created_at: str
    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class HealthCheck:
    id: int
    host_id: int
    name: str
    url: str
    interval_sec: int
    last_status: str
    last_checked_at: Optional[str]
    last_error: Optional[str]
    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Job:
    id: int
    type: str
    payload: str
    status: str
    attempts: int
    created_at: str
    updated_at: str
    result: Optional[str]
    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
