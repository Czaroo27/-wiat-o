"""Domain entities representing a simulated lighting device."""
from __future__ import annotations

import enum
from dataclasses import dataclass, field
from datetime import datetime, timezone


class DeviceState(str, enum.Enum):
    ON = "on"
    OFF = "off"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class Device:
    uuid: str
    name: str
    state: DeviceState = DeviceState.OFF
    registered_at: datetime = field(default_factory=_utcnow)
