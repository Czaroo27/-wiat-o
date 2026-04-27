"""Persistence layer for the Switch aggregate."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from webapp.models.orm import Switch, SwitchState


class SwitchRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, switch: Switch) -> Switch:
        self._session.add(switch)
        await self._session.commit()
        await self._session.refresh(switch)
        return switch

    async def get(self, uuid: str) -> Switch | None:
        return await self._session.get(Switch, uuid)

    async def list_all(self) -> list[Switch]:
        result = await self._session.execute(select(Switch).order_by(Switch.created_at))
        return list(result.scalars().all())

    async def update_state(self, uuid: str, state: SwitchState) -> Switch | None:
        switch = await self.get(uuid)
        if switch is None:
            return None
        switch.state = state
        await self._session.commit()
        await self._session.refresh(switch)
        return switch
