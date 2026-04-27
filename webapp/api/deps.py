"""FastAPI dependency providers wiring the 3 layers together per request."""
from __future__ import annotations

from typing import AsyncGenerator

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from webapp.database import SessionLocal
from webapp.mqtt.client import MqttGateway
from webapp.repositories.stats_repository import StatsRepository
from webapp.repositories.switch_repository import SwitchRepository
from webapp.services.stats_service import StatsService
from webapp.services.switch_service import PendingRegistration, SwitchService


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with SessionLocal() as session:
        yield session


def get_gateway(request: Request) -> MqttGateway:
    return request.app.state.mqtt


def get_pending(request: Request) -> dict[str, PendingRegistration]:
    return request.app.state.pending


def get_switch_service(
    session: AsyncSession = Depends(get_session),
    gateway: MqttGateway = Depends(get_gateway),
    pending: dict[str, PendingRegistration] = Depends(get_pending),
) -> SwitchService:
    return SwitchService(
        repo=SwitchRepository(session),
        stats_repo=StatsRepository(session),
        mqtt=gateway,
        pending=pending,
    )


def get_stats_service(
    session: AsyncSession = Depends(get_session),
) -> StatsService:
    return StatsService(SwitchRepository(session), StatsRepository(session))
