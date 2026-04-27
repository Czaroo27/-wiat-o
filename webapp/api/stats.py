"""HTTP endpoints exposing uptime statistics."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from webapp.api.deps import get_stats_service
from webapp.schemas.switch import SwitchStats
from webapp.services.stats_service import StatsService

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("", response_model=list[SwitchStats])
async def all_stats(
    service: StatsService = Depends(get_stats_service),
) -> list[SwitchStats]:
    return await service.for_all()


@router.get("/{uuid}", response_model=SwitchStats)
async def stats_for_switch(
    uuid: str,
    service: StatsService = Depends(get_stats_service),
) -> SwitchStats:
    stats = await service.for_switch(uuid)
    if stats is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Switch {uuid} not found")
    return stats
