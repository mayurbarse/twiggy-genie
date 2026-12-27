
from datetime import datetime, timezone

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Order


ORDER_STAGES = [
    ("PLACED", 0),
    ("ACCEPTED", 15),
    ("PREPARING", 30),
    ("OUT_FOR_DELIVERY", 45),
    ("DELIVERED", 60),
]


def advance_orders():
    db = SessionLocal()

    try:
        active_orders = db.scalars(
            select(Order).where(
                Order.status.in_([
                    "PLACED",
                    "ACCEPTED",
                    "PREPARING",
                    "OUT_FOR_DELIVERY",
                ])
            )
        ).all()

        now = datetime.now(timezone.utc)
        changed = 0

        for order in active_orders:
            created_at = order.created_at

            if created_at.tzinfo is None:
                created_at = created_at.replace(tzinfo=timezone.utc)

            elapsed = (now - created_at).total_seconds()

            new_status = "PLACED"

            for status_name, threshold in ORDER_STAGES:
                if elapsed >= threshold:
                    new_status = status_name

            if order.status != new_status:
                order.status = new_status
                changed += 1

        if changed:
            db.commit()

    finally:
        db.close()
