"""HTTP request/response schemas exposed by the FastAPI layer."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SwitchCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class SwitchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    uuid: str
    name: str
    state: Literal["on", "off"]
    created_at: datetime


class StateUpdate(BaseModel):
    state: Literal["on", "off"]


class SwitchStats(BaseModel):
    uuid: str
    name: str
    total_on_seconds: float
    currently_on: bool
    last_change_at: datetime | None = None
