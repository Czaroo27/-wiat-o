"""Persistence layer for state-change events used to compute statistics."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from webapp.models.orm import StateEvent, SwitchState


class StatsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def record(self, switch_uuid: str, state: SwitchState) -> StateEvent:
        event = StateEvent(switch_uuid=switch_uuid, state=state)
        self._session.add(event)
        await self._session.commit()
        await self._session.refresh(event)
        return event

    async def list_for(self, switch_uuid: str) -> list[StateEvent]:
        stmt = (
            select(StateEvent)
            .where(StateEvent.switch_uuid == switch_uuid)
            .order_by(StateEvent.occurred_at)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
