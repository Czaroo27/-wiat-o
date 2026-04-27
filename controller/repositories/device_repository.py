"""In-memory persistence for simulated devices."""
from __future__ import annotations

from controller.domain.device import Device


class DeviceRepository:
    def __init__(self) -> None:
        self._devices: dict[str, Device] = {}

    def add(self, device: Device) -> None:
        self._devices[device.uuid] = device

    def get(self, uuid: str) -> Device | None:
        return self._devices.get(uuid)

    def exists(self, uuid: str) -> bool:
        return uuid in self._devices

    def all(self) -> list[Device]:
        return list(self._devices.values())
