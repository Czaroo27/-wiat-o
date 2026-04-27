"""Routes inbound MQTT messages to the controller's use-cases."""
from __future__ import annotations

import json
import logging

import aiomqtt

from controller.services.device_service import DeviceService
from shared import topics

logger = logging.getLogger(__name__)


class ControllerRouter:
    def __init__(self, service: DeviceService) -> None:
        self._service = service

    async def handle(self, message: aiomqtt.Message) -> None:
        topic = str(message.topic)
        payload = _decode(message.payload)
        logger.info("recv %s -> %s", topic, payload)

        if topic == topics.REGISTER_REQUEST:
            await self._handle_register(payload)
            return

        parts = topic.split("/")
        if len(parts) == 3 and parts[0] == "switches" and parts[2] == "cmd":
            await self._service.apply_command(parts[1], payload)
            return

        logger.warning("unrouted MQTT message on %s", topic)

    async def _handle_register(self, payload: str) -> None:
        try:
            data = json.loads(payload)
            uuid = data["uuid"]
            name = data["name"]
        except (json.JSONDecodeError, KeyError, TypeError):
            logger.exception("invalid registration payload: %r", payload)
            return
        await self._service.register(uuid, name)


def _decode(payload: object) -> str:
    if isinstance(payload, (bytes, bytearray)):
        return payload.decode(errors="replace")
    return str(payload)
