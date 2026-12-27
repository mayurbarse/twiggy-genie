from sqlalchemy import inspect, text

from app.database import engine, SessionLocal
from app.models import Base, User, Restaurant, Dish

def test_database():
    Base.metadata.create_all(bind=engine)

    inspector = inspect(engine)

    expected_tables = {
        "users",
        "restaurants",
        "dishes",
        "carts",
        "cart_items",
        "orders",
        "order_items",
        "order_confirmations",
    }

    assert expected_tables.issubset(
        set(inspector.get_table_names())
    )

    with engine.connect() as connection:
        assert connection.execute(
            text("PRAGMA foreign_keys")
        ).scalar() == 1

    db = SessionLocal()

    try:
        user = User(
            name="Database Test",
            email="database-test@example.com",
            city="Bengaluru",
            diet="veg",
            allergens=["peanut"],
            default_budget=500
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        assert user.id is not None
        assert user.diet == "veg"

        db.delete(user)
        db.commit()

    finally:
        db.close()

    print("Database test passed!")


if __name__ == "__main__":
    test_database()