"""Routes inbound MQTT messages to the appropriate use-cases."""
from __future__ import annotations

import json
import logging

import aiomqtt

from shared import topics
from webapp.database import SessionLocal
from webapp.models.orm import SwitchState
from webapp.repositories.stats_repository import StatsRepository
from webapp.repositories.switch_repository import SwitchRepository
from webapp.services.switch_service import PendingRegistration, SwitchService

logger = logging.getLogger(__name__)


class MqttRouter:
    def __init__(self, pending: dict[str, PendingRegistration]) -> None:
        self._pending = pending

    async def handle(self, message: aiomqtt.Message) -> None:
        topic = str(message.topic)
        payload = _decode(message.payload)
        logger.info("recv %s -> %s", topic, payload)

        if topic == topics.REGISTER_ACK:
            self._handle_register_ack(payload)
            return

        parts = topic.split("/")
        if len(parts) == 3 and parts[0] == "switches" and parts[2] == "state":
            await self._handle_state(parts[1], payload)
            return

        logger.warning("unrouted MQTT message on %s", topic)

    def _handle_register_ack(self, payload: str) -> None:
        try:
            data = json.loads(payload)
            uuid = data["uuid"]
        except (json.JSONDecodeError, KeyError, TypeError):
            logger.exception("invalid registration ack payload: %r", payload)
            return
        pending = self._pending.get(uuid)
        if pending is None:
            logger.warning("no pending registration for %s", uuid)
            return
        pending.event.set()

    async def _handle_state(self, uuid: str, payload: str) -> None:
        try:
            state = SwitchState(payload.strip().lower())
        except ValueError:
            logger.warning("unknown state %r for %s", payload, uuid)
            return
        async with SessionLocal() as session:
            service = SwitchService(
                repo=SwitchRepository(session),
                stats_repo=StatsRepository(session),
                mqtt=None,  # type: ignore[arg-type]  # not used on the inbound path
                pending=self._pending,
            )
            await service.apply_reported_state(uuid, state)


def _decode(payload: object) -> str:
    if isinstance(payload, (bytes, bytearray)):
        return payload.decode(errors="replace")
    return str(payload)
