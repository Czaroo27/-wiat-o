"""Outbound MQTT publishes for the controller (registration ack and state reports)."""
from __future__ import annotations

import json
import logging

import aiomqtt

from controller.domain.device import DeviceState
from shared import topics

logger = logging.getLogger(__name__)


class MqttNotifier:
    def __init__(self, client: aiomqtt.Client) -> None:
        self._client = client

    async def ack_registration(self, uuid: str, name: str) -> None:
        payload = json.dumps({"uuid": uuid, "name": name})
        logger.info("publish %s <- %s", topics.REGISTER_ACK, payload)
        await self._client.publish(topics.REGISTER_ACK, payload, qos=1)

    async def report_state(self, uuid: str, state: DeviceState) -> None:
        topic = topics.state_topic(uuid)
        logger.info("publish %s <- %s", topic, state.value)
        await self._client.publish(topic, state.value, qos=1)
