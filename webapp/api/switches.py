"""HTTP endpoints for the Switch resource."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from webapp.api.deps import get_switch_service
from webapp.models.orm import SwitchState
from webapp.schemas.switch import StateUpdate, SwitchCreate, SwitchOut
from webapp.services.switch_service import (
    RegistrationTimeoutError,
    SwitchNotFoundError,
    SwitchService,
)

router = APIRouter(prefix="/switches", tags=["switches"])


@router.post("", response_model=SwitchOut, status_code=status.HTTP_201_CREATED)
async def create_switch(
    payload: SwitchCreate,
    service: SwitchService = Depends(get_switch_service),
) -> SwitchOut:
    try:
        switch = await service.register(payload.name)
    except RegistrationTimeoutError as exc:
        raise HTTPException(status.HTTP_504_GATEWAY_TIMEOUT, str(exc))
    return SwitchOut.model_validate(switch)


@router.get("", response_model=list[SwitchOut])
async def list_switches(
    service: SwitchService = Depends(get_switch_service),
) -> list[SwitchOut]:
    switches = await service.list_all()
    return [SwitchOut.model_validate(s) for s in switches]


@router.get("/{uuid}", response_model=SwitchOut)
async def get_switch(
    uuid: str,
    service: SwitchService = Depends(get_switch_service),
) -> SwitchOut:
    try:
        switch = await service.get(uuid)
    except SwitchNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Switch {uuid} not found")
    return SwitchOut.model_validate(switch)


@router.put("/{uuid}/state", response_model=SwitchOut)
async def set_switch_state(
    uuid: str,
    payload: StateUpdate,
    service: SwitchService = Depends(get_switch_service),
) -> SwitchOut:
    try:
        switch = await service.request_state(uuid, SwitchState(payload.state))
    except SwitchNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Switch {uuid} not found")
    return SwitchOut.model_validate(switch)
