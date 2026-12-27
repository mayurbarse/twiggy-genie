
import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Restaurant, Dish


BASE_DIR = Path(__file__).resolve().parent
SEED_DIR = BASE_DIR / "seed"


def load_json(filename: str):
    file_path = SEED_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"Dataset file not found: {file_path}")

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def seed_restaurants(db: Session):
    restaurants = load_json("restaurants.json")

    existing = {
        restaurant.id: restaurant
        for restaurant in db.scalars(select(Restaurant)).all()
    }

    inserted = 0
    updated = 0

    for item in restaurants:
        restaurant_id = item["id"]

        restaurant = existing.get(restaurant_id)

        if restaurant is None:
            restaurant = Restaurant(id=restaurant_id)
            db.add(restaurant)
            inserted += 1
        else:
            updated += 1

        restaurant.name = item["name"]
        restaurant.city = item["city"]
        restaurant.cuisine = item["cuisine"]
        restaurant.description = item["description"]
        restaurant.latitude = float(item["lat"])
        restaurant.longitude = float(item["lng"])
        restaurant.rating = float(item["rating"])
        restaurant.open_hours = item["open_hours"]
        restaurant.is_open = bool(item["is_open"])
        restaurant.price_band = int(item["price_band"])

    db.flush()

    print(
        f"Restaurants: {inserted} inserted, "
        f"{updated} updated"
    )


def seed_dishes(db: Session):
    dishes = load_json("dishes.json")

    existing = {
        dish.id: dish
        for dish in db.scalars(select(Dish)).all()
    }

    inserted = 0
    updated = 0

    for item in dishes:
        dish_id = item["id"]

        if db.get(Restaurant, item["restaurant_id"]) is None:
            raise ValueError(
                f"Restaurant {item['restaurant_id']} "
                f"not found for dish {dish_id}"
            )

        dish = existing.get(dish_id)

        if dish is None:
            dish = Dish(id=dish_id)
            db.add(dish)
            inserted += 1
        else:
            updated += 1

        dish.restaurant_id = item["restaurant_id"]
        dish.name = item["name"]
        dish.veg_type = item["veg_type"]
        dish.jain_friendly = bool(item["jain_friendly"])
        dish.spice_level = int(item["spice_level"])
        dish.allergens = item["allergens"]
        dish.price = item["price"]
        dish.prep_minutes = int(item["prep_minutes"])
        dish.rating = float(item["rating"])

    db.flush()

    print(
        f"Dishes: {inserted} inserted, "
        f"{updated} updated"
    )


def main():
    db = SessionLocal()

    try:
        print("\n========== TWIGGY GENIE DATA SEED ==========\n")

        seed_restaurants(db)
        seed_dishes(db)

        db.commit()

        print("\nDatabase seeding completed successfully!")

    except Exception as error:
        db.rollback()
        print(f"\nSEEDING FAILED: {error}")
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()

