from sqlalchemy import (
    Boolean,
    Float,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.commerce import Dish


class Restaurant(Base):
    __tablename__ = "restaurants"

    id: Mapped[str] = mapped_column(String(20), primary_key=True)

    name: Mapped[str] = mapped_column(String(200), nullable=False)

    city: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True
    )

    cuisine: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True
    )

    description: Mapped[str] = mapped_column(Text, nullable=False)

    latitude: Mapped[float] = mapped_column(Float, nullable=False)

    longitude: Mapped[float] = mapped_column(Float, nullable=False)

    rating: Mapped[float] = mapped_column(Float, nullable=False)

    open_hours: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    is_open: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, index=True
    )

    price_band: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    dishes: Mapped[list["Dish"]] = relationship(
        back_populates="restaurant",
        cascade="all, delete-orphan"
    )