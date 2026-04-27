"""SQLAlchemy ORM models for switches and their state events."""
from __future__ import annotations

import enum
from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from webapp.database import Base


class SwitchState(str, enum.Enum):
    ON = "on"
    OFF = "off"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Switch(Base):
    __tablename__ = "switches"

    uuid: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    state: Mapped[SwitchState] = mapped_column(
        SAEnum(SwitchState, name="switch_state"), default=SwitchState.OFF, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    events: Mapped[list["StateEvent"]] = relationship(
        back_populates="switch",
        cascade="all, delete-orphan",
        order_by="StateEvent.occurred_at",
    )


class StateEvent(Base):
    __tablename__ = "state_events"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    switch_uuid: Mapped[str] = mapped_column(
        ForeignKey("switches.uuid", ondelete="CASCADE"), index=True, nullable=False
    )
    state: Mapped[SwitchState] = mapped_column(
        SAEnum(SwitchState, name="switch_state"), nullable=False
    )
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    switch: Mapped[Switch] = relationship(back_populates="events")
