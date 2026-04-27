"""Thin facade around the active aiomqtt client used for outbound publishes."""
from __future__ import annotations

import asyncio
import logging

import aiomqtt

logger = logging.getLogger(__name__)


class MqttGateway:
    """Lifetime-managed publishing facade.

    The MQTT background task attaches/detaches the live ``aiomqtt.Client``
    while the service layer interacts only with this stable handle.
    """

    def __init__(self) -> None:
        self._client: aiomqtt.Client | None = None
        self._ready = asyncio.Event()

    def attach(self, client: aiomqtt.Client) -> None:
        self._client = client
        self._ready.set()

    def detach(self) -> None:
        self._client = None
        self._ready.clear()

    async def publish(self, topic: str, payload: str) -> None:
        await self._ready.wait()
        assert self._client is not None
        logger.info("publish %s <- %s", topic, payload)
        await self._client.publish(topic, payload, qos=1)
