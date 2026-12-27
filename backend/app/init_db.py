from sqlalchemy import inspect, text

from app.database import engine
from app.models import Base

# Create all database tables
Base.metadata.create_all(bind=engine)

inspector = inspect(engine)

print("\n========== TWIGGY GENIE DATABASE ==========")

for table_name in inspector.get_table_names():
    print(f"Table created: {table_name}")

with engine.connect() as connection:
    foreign_keys = connection.execute(
        text("PRAGMA foreign_keys")
    ).scalar()

print("\nForeign key enforcement:", foreign_keys)

assert foreign_keys == 1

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

actual_tables = set(inspector.get_table_names())

missing = expected_tables - actual_tables

assert not missing, f"Missing tables: {missing}"

print("\nSUCCESS: All database tables created!")