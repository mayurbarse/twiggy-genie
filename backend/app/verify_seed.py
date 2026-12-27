
from sqlalchemy import func, select

from app.database import SessionLocal
from app.models import Restaurant, Dish


def main():
    db = SessionLocal()

    try:
        restaurant_count = db.scalar(
            select(func.count()).select_from(Restaurant)
        )

        dish_count = db.scalar(
            select(func.count()).select_from(Dish)
        )

        invalid_references = db.scalar(
            select(func.count())
            .select_from(Dish)
            .outerjoin(
                Restaurant,
                Dish.restaurant_id == Restaurant.id
            )
            .where(Restaurant.id.is_(None))
        )

        city_counts = db.execute(
            select(
                Restaurant.city,
                func.count(Restaurant.id)
            ).group_by(Restaurant.city)
        ).all()

        cuisine_counts = db.execute(
            select(
                Restaurant.cuisine,
                func.count(Restaurant.id)
            ).group_by(Restaurant.cuisine)
        ).all()

        print("\n========== DATABASE VERIFICATION ==========")

        print(f"Restaurants: {restaurant_count}")
        print(f"Dishes: {dish_count}")
        print(f"Invalid dish references: {invalid_references}")

        print("\nRestaurants by city:")

        for city, count in city_counts:
            print(f"{city}: {count}")

        print("\nRestaurants by cuisine:")

        for cuisine, count in cuisine_counts:
            print(f"{cuisine}: {count}")

        print("\nSample restaurant:")

        restaurant = db.get(Restaurant, "R001")

        if restaurant:
            print(restaurant.name)
            print(restaurant.city)
            print(restaurant.cuisine)

        print("\nSample dish:")

        dish = db.get(Dish, "D0001")

        if dish:
            print(dish.name)
            print(dish.veg_type)
            print(dish.price)

        assert restaurant_count == 120
        assert dish_count == 3000
        assert invalid_references == 0

        assert restaurant is not None
        assert dish is not None

        print("\nSUCCESS: All dataset records verified!")

    finally:
        db.close()


if __name__ == "__main__":
    main()
