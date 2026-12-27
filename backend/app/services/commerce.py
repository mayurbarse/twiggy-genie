
import hashlib
import json
import math
import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import (
    User,
    Restaurant,
    Dish,
    Cart,
    CartItem,
    Order,
    OrderItem,
    OrderConfirmation,
)


DELIVERY_FEE = 30
CONFIRMATION_MINUTES = 5
HIGH_VALUE_LIMIT = 2000


def utc_now():
    return datetime.now(timezone.utc)


def normalize_allergen(value: str) -> str:
    """Normalize common singular/plural allergen names."""
    normalized = str(value).strip().lower()

    aliases = {
        "peanuts": "peanut",
        "groundnut": "peanut",
        "groundnuts": "peanut",
        "milk": "dairy",
        "eggs": "egg",
        "wheat": "gluten",
    }

    return aliases.get(normalized, normalized)


def calculate_distance_km(user: User, restaurant: Restaurant) -> float:
    if user.latitude is None or user.longitude is None:
        return 5.0

    earth_radius = 6371.0

    lat1 = math.radians(user.latitude)
    lat2 = math.radians(restaurant.latitude)
    delta_lat = math.radians(restaurant.latitude - user.latitude)
    delta_lon = math.radians(restaurant.longitude - user.longitude)

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    return earth_radius * 2 * math.atan2(
        math.sqrt(a), math.sqrt(1 - a)
    )


def calculate_eta(user: User, restaurant: Restaurant, prep_minutes=0):
    distance = calculate_distance_km(user, restaurant)
    travel_minutes = math.ceil((distance / 25) * 60)
    return int(prep_minutes) + travel_minutes


def get_active_cart(db: Session, user_id: int, create=False):
    cart = db.scalar(
        select(Cart)
        .options(joinedload(Cart.items).joinedload(CartItem.dish))
        .where(
            Cart.user_id == user_id,
            Cart.status == "active",
        )
        .order_by(Cart.id.desc())
    )

    if cart is None and create:
        cart = Cart(user_id=user_id, status="active")
        db.add(cart)
        db.flush()

    return cart


def validate_dish_for_user(dish: Dish, user: User):
    if user.diet == "veg" and dish.veg_type != "veg":
        raise HTTPException(
            400,
            f"{dish.name} does not match your vegetarian profile",
        )

    if user.diet == "jain" and (
        dish.veg_type != "veg" or not dish.jain_friendly
    ):
        raise HTTPException(
            400,
            f"{dish.name} is not Jain-friendly",
        )

    if user.diet == "eggetarian" and dish.veg_type == "nonveg":
        raise HTTPException(
            400,
            f"{dish.name} does not match your eggetarian profile",
        )

    blocked = {
        normalize_allergen(item)
        for item in (user.allergens or [])
        if str(item).strip()
    }

    dish_allergens = {
        normalize_allergen(item)
        for item in (dish.allergens or [])
        if str(item).strip()
    }

    conflicts = blocked.intersection(dish_allergens)

    if conflicts:
        raise HTTPException(
            400,
            f"{dish.name} contains a profile allergen and cannot be added",
        )


def get_cart_items(db: Session, cart: Cart):
    return db.scalars(
        select(CartItem)
        .options(
            joinedload(CartItem.dish)
            .joinedload(Dish.restaurant)
        )
        .where(CartItem.cart_id == cart.id)
        .order_by(CartItem.id)
    ).all()


def serialize_cart_items(items):
    result = []
    subtotal = 0.0
    item_count = 0

    for item in items:
        dish = item.dish
        restaurant = dish.restaurant

        price = float(dish.price)
        line_total = round(price * item.quantity, 2)

        result.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "restaurant_id": restaurant.id,
            "restaurant_name": restaurant.name,
            "quantity": item.quantity,
            "unit_price": price,
            "subtotal": line_total,
        })

        subtotal += line_total
        item_count += item.quantity

    return result, item_count, round(subtotal, 2)


def cart_fingerprint(items, delivery_address):
    payload = {
        "items": sorted([
            [
                item.dish_id,
                item.quantity,
                str(item.dish.price),
            ]
            for item in items
        ]),
        "delivery_address": delivery_address.strip(),
    }

    encoded = json.dumps(
        payload,
        sort_keys=True,
    ).encode("utf-8")

    return hashlib.sha256(encoded).hexdigest()


def get_cart_restaurant(items):
    restaurant_ids = {
        item.dish.restaurant_id for item in items
    }

    if len(restaurant_ids) != 1:
        raise HTTPException(
            400,
            "Your cart must contain dishes from exactly one restaurant",
        )

    return items[0].dish.restaurant


def invalidate_unused_confirmations(db: Session, user_id: int):
    old_confirmations = db.scalars(
        select(OrderConfirmation).where(
            OrderConfirmation.user_id == user_id,
            OrderConfirmation.used_at.is_(None),
        )
    ).all()

    for confirmation in old_confirmations:
        confirmation.used_at = utc_now()


def create_order_preview(
    db: Session,
    user: User,
    delivery_address: str | None = None,
    high_value_confirmed: bool = False,
):
    cart = get_active_cart(db, user.id)

    if cart is None:
        raise HTTPException(400, "Your cart is empty")

    items = get_cart_items(db, cart)

    if not items:
        raise HTTPException(400, "Your cart is empty")

    restaurant = get_cart_restaurant(items)

    if not restaurant.is_open:
        raise HTTPException(
            400,
            "This restaurant is currently closed",
        )

    for item in items:
        validate_dish_for_user(item.dish, user)

    address = (delivery_address or user.address or "").strip()

    if not address:
        raise HTTPException(
            400,
            "Please add a delivery address to your profile",
        )

    if user.address and address != user.address.strip():
        raise HTTPException(
            400,
            "Update your profile delivery address before ordering",
        )

    serialized, _, subtotal = serialize_cart_items(items)

    delivery_fee = DELIVERY_FEE
    total = round(subtotal + delivery_fee, 2)

    if total > HIGH_VALUE_LIMIT and not high_value_confirmed:
        return {
            "requires_additional_confirmation": True,
            "message": (
                "Your order exceeds ₹2,000. "
                "Please explicitly confirm that you want to continue."
            ),
            "restaurant_name": restaurant.name,
            "subtotal": subtotal,
            "delivery_fee": delivery_fee,
            "total": total,
            "currency": "INR",
        }

    fingerprint = cart_fingerprint(items, address)

    invalidate_unused_confirmations(db, user.id)

    confirmation_id = secrets.token_urlsafe(32)

    expires_at = utc_now() + timedelta(
        minutes=CONFIRMATION_MINUTES
    )

    confirmation = OrderConfirmation(
        confirmation_id=confirmation_id,
        user_id=user.id,
        cart_fingerprint=fingerprint,
        expires_at=expires_at,
    )

    db.add(confirmation)
    db.commit()

    return {
        "requires_additional_confirmation": False,
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "items": serialized,
        "subtotal": subtotal,
        "delivery_fee": delivery_fee,
        "total": total,
        "currency": "INR",
        "confirmation_id": confirmation_id,
        "expires_in_seconds": CONFIRMATION_MINUTES * 60,
    }


def place_order(
    db: Session,
    user: User,
    confirmation_id: str,
):
    confirmation = db.scalar(
        select(OrderConfirmation).where(
            OrderConfirmation.confirmation_id == confirmation_id,
            OrderConfirmation.user_id == user.id,
        )
    )

    if confirmation is None:
        raise HTTPException(
            400,
            "Invalid confirmation ID",
        )

    if confirmation.used_at is not None:
        raise HTTPException(
            400,
            "This confirmation ID has already been used",
        )

    now = utc_now()
    expiry = confirmation.expires_at

    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)

    if expiry <= now:
        raise HTTPException(
            400,
            "Confirmation ID has expired. Preview your order again",
        )

    cart = get_active_cart(db, user.id)

    if cart is None:
        raise HTTPException(400, "Your cart is empty")

    items = get_cart_items(db, cart)

    if not items:
        raise HTTPException(400, "Your cart is empty")

    restaurant = get_cart_restaurant(items)

    if not restaurant.is_open:
        raise HTTPException(
            400,
            "This restaurant is currently closed",
        )

    for item in items:
        validate_dish_for_user(item.dish, user)

    address = (user.address or "").strip()

    if not address:
        raise HTTPException(
            400,
            "Please add a delivery address to your profile",
        )

    current_fingerprint = cart_fingerprint(items, address)

    if current_fingerprint != confirmation.cart_fingerprint:
        raise HTTPException(
            400,
            "Your cart or delivery address changed. Preview the order again",
        )

    serialized, _, subtotal = serialize_cart_items(items)

    total = round(subtotal + DELIVERY_FEE, 2)

    if total > HIGH_VALUE_LIMIT:
        raise HTTPException(
            400,
            "Additional confirmation is required for orders above ₹2,000",
        )

    # Mark the confirmation used in the same transaction as order creation.
    confirmation.used_at = now

    order = Order(
        user_id=user.id,
        restaurant_id=restaurant.id,
        status="PLACED",
        total_amount=Decimal(str(total)),
        delivery_address=address,
    )

    db.add(order)
    db.flush()

    for item in items:
        db.add(
            OrderItem(
                order_id=order.id,
                dish_id=item.dish_id,
                dish_name=item.dish.name,
                quantity=item.quantity,
                unit_price=item.dish.price,
            )
        )

    cart.status = "ordered"

    db.commit()
    db.refresh(order)

    prep_minutes = sum(
        item.dish.prep_minutes * item.quantity
        for item in items
    )

    eta = max(
        calculate_eta(user, restaurant, prep_minutes),
        1,
    )

    return {
        "order_id": order.id,
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "status": order.status,
        "items": serialized,
        "total_amount": total,
        "delivery_address": address,
        "created_at": order.created_at.isoformat(),
        "estimated_delivery_minutes": eta,
    }


def serialize_order(db: Session, order: Order, user: User):
    items = db.scalars(
        select(OrderItem)
        .where(OrderItem.order_id == order.id)
    ).all()

    serialized = []

    for item in items:
        serialized.append({
            "dish_id": item.dish_id,
            "dish_name": item.dish_name,
            "restaurant_id": order.restaurant_id,
            "restaurant_name": order.restaurant.name,
            "quantity": item.quantity,
            "unit_price": float(item.unit_price),
            "subtotal": round(
                float(item.unit_price) * item.quantity,
                2,
            ),
        })

    return {
        "order_id": order.id,
        "restaurant_id": order.restaurant_id,
        "restaurant_name": order.restaurant.name,
        "status": order.status,
        "items": serialized,
        "total_amount": float(order.total_amount),
        "delivery_address": order.delivery_address,
        "created_at": order.created_at.isoformat(),
        "estimated_delivery_minutes": None,
    }
