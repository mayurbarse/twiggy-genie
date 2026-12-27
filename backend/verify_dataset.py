
import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "app" / "seed"

def load_json(filename):
    with open(DATA_DIR / filename, "r", encoding="utf-8") as file:
        return json.load(file)

restaurants = load_json("restaurants.json")
dishes = load_json("dishes.json")
intents = load_json("intents.json")

restaurant_ids = {r["id"] for r in restaurants}

invalid_dishes = [
    d for d in dishes
    if d["restaurant_id"] not in restaurant_ids
]

print("\n========== DATASET VERIFICATION ==========")
print("Restaurants:", len(restaurants))
print("Dishes:", len(dishes))
print("Intents:", len(intents))
print("Unique restaurant IDs:", len(restaurant_ids))
print("Unique dish IDs:", len({d["id"] for d in dishes}))
print("Invalid restaurant references:", len(invalid_dishes))

assert len(restaurants) == 120
assert len(dishes) == 3000
assert len(intents) == 40
assert len(restaurant_ids) == 120
assert len({d["id"] for d in dishes}) == 3000
assert not invalid_dishes

print("\nSUCCESS: Dataset is valid!")
