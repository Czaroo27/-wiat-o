"""Controller entrypoint: connects to MQTT and routes messages to the service layer."""
from __future__ import annotations

import asyncio
import logging
import sys

# aiomqtt (via paho) needs add_reader/add_writer, unsupported by Windows'
# default ProactorEventLoop. Switch to the selector policy before any loop runs.
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import aiomqtt

from controller.config import settings
from controller.mqtt.handlers import ControllerRouter
from controller.mqtt.notifier import MqttNotifier
from controller.repositories.device_repository import DeviceRepository
from controller.services.device_service import DeviceService
from shared import topics

logger = logging.getLogger(__name__)


async def run() -> None:
    repo = DeviceRepository()
    while True:
        try:
            async with aiomqtt.Client(settings.mqtt_host, settings.mqtt_port) as client:
                logger.info("MQTT connected to %s:%s", settings.mqtt_host, settings.mqtt_port)
                notifier = MqttNotifier(client)
                service = DeviceService(repo, notifier)
                router = ControllerRouter(service)

                await client.subscribe(topics.REGISTER_REQUEST)
                await client.subscribe(topics.CMD_TOPIC_PATTERN)

                async for message in client.messages:
                    try:
                        await router.handle(message)
                    except Exception:
                        logger.exception("error while handling MQTT message")
        except aiomqtt.MqttError as exc:
            logger.warning(
                "MQTT connection lost (%s); retrying in %.1fs",
                exc,
                settings.mqtt_reconnect_delay,
            )
            await asyncio.sleep(settings.mqtt_reconnect_delay)


def main() -> None:
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        logger.info("controller stopped")


if __name__ == "__main__":
    main()
