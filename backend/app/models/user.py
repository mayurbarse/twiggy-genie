from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    Integer,
    JSON,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.commerce import Cart, Order, OrderConfirmation


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    name: Mapped[str | None] = mapped_column(String(100), nullable=True)

    email: Mapped[str | None] = mapped_column(
        String(255), unique=True, index=True, nullable=True
    )

    password_hash: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )

    address: Mapped[str | None] = mapped_column(String(500), nullable=True)

    city: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True
    )

    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)

    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)

    diet: Mapped[str] = mapped_column(
        String(20), nullable=False, default="veg"
    )

    allergens: Mapped[list] = mapped_column(
        JSON, nullable=False, default=list
    )

    default_budget: Mapped[int] = mapped_column(
        Integer, nullable=False, default=500
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    carts: Mapped[list["Cart"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan"
    )

    orders: Mapped[list["Order"]] = relationship(
        back_populates="user"
    )

    confirmations: Mapped[list["OrderConfirmation"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan"
    )