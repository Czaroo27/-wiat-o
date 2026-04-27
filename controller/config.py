"""Runtime configuration for the controller simulator."""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    mqtt_host: str = os.getenv("MQTT_HOST", "localhost")
    mqtt_port: int = int(os.getenv("MQTT_PORT", "1883"))
    mqtt_reconnect_delay: float = float(os.getenv("MQTT_RECONNECT_DELAY", "3.0"))
    log_level: str = os.getenv("LOG_LEVEL", "INFO")


settings = Settings()
