"""Use-cases for simulated devices: registration and command application."""
from __future__ import annotations

import logging

from controller.domain.device import Device, DeviceState
from controller.mqtt.notifier import MqttNotifier
from controller.repositories.device_repository import DeviceRepository

logger = logging.getLogger(__name__)


class DeviceService:
    def __init__(self, repo: DeviceRepository, notifier: MqttNotifier) -> None:
        self._repo = repo
        self._notifier = notifier

    async def register(self, uuid: str, name: str) -> Device:
        device = self._repo.get(uuid)
        if device is None:
            device = Device(uuid=uuid, name=name)
            self._repo.add(device)
            logger.info("[REGISTER] uuid=%s name=%r", uuid, name)
        else:
            logger.info("[RE-REGISTER] uuid=%s already known as %r", uuid, device.name)
        await self._notifier.ack_registration(uuid, device.name)
        return device

    async def apply_command(self, uuid: str, command: str) -> None:
        device = self._repo.get(uuid)
        if device is None:
            logger.warning("[CMD] dropping command for unknown device uuid=%s", uuid)
            return
        try:
            desired = DeviceState(command.strip().lower())
        except ValueError:
            logger.warning("[CMD] invalid command %r for uuid=%s", command, uuid)
            return
        if device.state == desired:
            logger.info("[CMD] uuid=%s already %s", uuid, desired.value)
        else:
            logger.info("[CMD] uuid=%s %s -> %s", uuid, device.state.value, desired.value)
            device.state = desired
        await self._notifier.report_state(uuid, desired)
