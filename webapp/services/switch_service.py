"""Use-cases for managing switches."""
from __future__ import annotations

import asyncio
import json
import logging
import uuid as uuid_lib
from dataclasses import dataclass

from shared import topics
from webapp.config import settings
from webapp.models.orm import Switch, SwitchState
from webapp.mqtt.client import MqttGateway
from webapp.repositories.stats_repository import StatsRepository
from webapp.repositories.switch_repository import SwitchRepository

logger = logging.getLogger(__name__)


class SwitchNotFoundError(Exception):
    pass


class RegistrationTimeoutError(Exception):
    pass


@dataclass
class PendingRegistration:
    name: str
    event: asyncio.Event


class SwitchService:
    """Business logic orchestrating repositories and the MQTT gateway."""

    def __init__(
        self,
        repo: SwitchRepository,
        stats_repo: StatsRepository,
        mqtt: MqttGateway,
        pending: dict[str, PendingRegistration],
    ) -> None:
        self._repo = repo
        self._stats = stats_repo
        self._mqtt = mqtt
        self._pending = pending

    async def register(self, name: str) -> Switch:
        new_uuid = str(uuid_lib.uuid4())
        ack = asyncio.Event()
        self._pending[new_uuid] = PendingRegistration(name=name, event=ack)
        try:
            await asyncio.wait_for(
                self._await_ack(new_uuid, name, ack),
                timeout=settings.register_ack_timeout,
            )
        except asyncio.TimeoutError as exc:
            raise RegistrationTimeoutError(
                f"Controller did not acknowledge registration within "
                f"{settings.register_ack_timeout}s"
            ) from exc
        finally:
            self._pending.pop(new_uuid, None)

        switch = Switch(uuid=new_uuid, name=name, state=SwitchState.OFF)
        return await self._repo.add(switch)

    async def _await_ack(self, uuid: str, name: str, ack: asyncio.Event) -> None:
        await self._mqtt.publish(
            topics.REGISTER_REQUEST,
            json.dumps({"uuid": uuid, "name": name}),
        )
        await ack.wait()

    async def list_all(self) -> list[Switch]:
        return await self._repo.list_all()

    async def get(self, uuid: str) -> Switch:
        switch = await self._repo.get(uuid)
        if switch is None:
            raise SwitchNotFoundError(uuid)
        return switch

    async def request_state(self, uuid: str, desired: SwitchState) -> Switch:
        """Issue an ON/OFF command. Local state is updated when the controller
        confirms the change via the state topic."""
        switch = await self.get(uuid)
        await self._mqtt.publish(topics.cmd_topic(uuid), desired.value)
        return switch

    async def apply_reported_state(self, uuid: str, state: SwitchState) -> None:
        """Persist a state change reported by the controller and record stats."""
        switch = await self._repo.get(uuid)
        if switch is None:
            logger.warning("Ignoring state report for unknown switch %s", uuid)
            return
        if switch.state == state:
            return
        await self._repo.update_state(uuid, state)
        await self._stats.record(uuid, state)
