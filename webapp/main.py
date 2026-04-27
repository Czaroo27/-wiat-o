"""FastAPI application entrypoint with the MQTT background loop.

On Windows the selector event loop policy must be installed *before* uvicorn
creates its loop (see ``webapp/__main__.py``); the setup here is only a guard
for direct ``asyncio.run`` callers.
"""
from __future__ import annotations

import asyncio
import logging
import sys
from contextlib import asynccontextmanager

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import aiomqtt
from fastapi import FastAPI

from shared import topics
from webapp.api import stats as stats_routes
from webapp.api import switches as switch_routes
from webapp.config import settings
from webapp.database import init_db
from webapp.mqtt.client import MqttGateway
from webapp.mqtt.handlers import MqttRouter
from webapp.services.switch_service import PendingRegistration

logger = logging.getLogger(__name__)


async def _mqtt_loop(app: FastAPI) -> None:
    """Maintain the MQTT connection, dispatch incoming messages, reconnect on failure."""
    gateway: MqttGateway = app.state.mqtt
    router: MqttRouter = app.state.mqtt_router
    while True:
        try:
            async with aiomqtt.Client(settings.mqtt_host, settings.mqtt_port) as client:
                logger.info("MQTT connected to %s:%s", settings.mqtt_host, settings.mqtt_port)
                gateway.attach(client)
                await client.subscribe(topics.REGISTER_ACK)
                await client.subscribe(topics.STATE_TOPIC_PATTERN)
                async for message in client.messages:
                    try:
                        await router.handle(message)
                    except Exception:
                        logger.exception("error while handling MQTT message")
        except aiomqtt.MqttError as exc:
            logger.warning("MQTT connection lost (%s); retrying in %.1fs", exc, settings.mqtt_reconnect_delay)
        except asyncio.CancelledError:
            gateway.detach()
            raise
        finally:
            gateway.detach()
        await asyncio.sleep(settings.mqtt_reconnect_delay)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    await init_db()
    app.state.mqtt = MqttGateway()
    app.state.pending = {}
    app.state.mqtt_router = MqttRouter(app.state.pending)
    task = asyncio.create_task(_mqtt_loop(app), name="mqtt-loop")
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(title="Światło - light switches", version="1.0.0", lifespan=lifespan)
app.include_router(switch_routes.router)
app.include_router(stats_routes.router)


@app.get("/health", tags=["meta"])
async def health() -> dict[str, str]:
    mqtt_state = "up" if app.state.mqtt._ready.is_set() else "down"  # noqa: SLF001
    return {"status": "ok", "mqtt": mqtt_state}
