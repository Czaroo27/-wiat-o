"""Computes uptime statistics from recorded state events."""
from __future__ import annotations

from datetime import datetime, timezone

from webapp.models.orm import SwitchState
from webapp.repositories.stats_repository import StatsRepository
from webapp.repositories.switch_repository import SwitchRepository
from webapp.schemas.switch import SwitchStats


class StatsService:
    def __init__(self, switch_repo: SwitchRepository, stats_repo: StatsRepository) -> None:
        self._switches = switch_repo
        self._events = stats_repo

    async def for_switch(self, uuid: str) -> SwitchStats | None:
        switch = await self._switches.get(uuid)
        if switch is None:
            return None
        events = await self._events.list_for(uuid)

        total_on = 0.0
        on_since: datetime | None = None
        last_change: datetime | None = None

        for event in events:
            last_change = event.occurred_at
            if event.state == SwitchState.ON and on_since is None:
                on_since = event.occurred_at
            elif event.state == SwitchState.OFF and on_since is not None:
                total_on += (event.occurred_at - on_since).total_seconds()
                on_since = None

        currently_on = on_since is not None
        if currently_on and on_since is not None:
            total_on += (datetime.now(timezone.utc) - on_since).total_seconds()

        return SwitchStats(
            uuid=switch.uuid,
            name=switch.name,
            total_on_seconds=round(total_on, 2),
            currently_on=currently_on,
            last_change_at=last_change,
        )

    async def for_all(self) -> list[SwitchStats]:
        switches = await self._switches.list_all()
        out: list[SwitchStats] = []
        for switch in switches:
            stats = await self.for_switch(switch.uuid)
            if stats is not None:
                out.append(stats)
        return out
