
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import User, Restaurant, Dish, Cart, CartItem, Order
from app.security import get_current_user
from app.schemas.commerce import (
    CartItemCreate,
    CartResponse,
    OrderPreviewRequest,
    PlaceOrderRequest,
)
from app.services.commerce import (
    get_active_cart,
    get_cart_items,
    serialize_cart_items,
    calculate_eta,
    validate_dish_for_user,
    create_order_preview,
    place_order,
    serialize_order,
)

router = APIRouter(tags=["Commerce"])


@router.get("/api/restaurants")
def search_restaurants(
    cuisine: str | None = None,
    veg_only: bool = False,
    jain_only: bool = False,
    min_rating: float | None = Query(default=None, ge=0, le=5),
    max_price: int | None = Query(default=None, ge=0),
    max_eta: int | None = Query(default=None, ge=1),
    city: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    selected_city = city or user.city

    query = select(Restaurant).where(
        Restaurant.city.ilike(selected_city)
    )

    if cuisine:
        query = query.where(
            Restaurant.cuisine.ilike(f"%{cuisine}%")
        )

    if min_rating is not None:
        query = query.where(Restaurant.rating >= min_rating)

    if max_price is not None:
        query = query.where(Restaurant.price_band <= max_price)

    restaurants = db.scalars(
        query.order_by(Restaurant.rating.desc())
    ).all()

    results = []

    for restaurant in restaurants:
        dish_query = select(Dish).where(
            Dish.restaurant_id == restaurant.id
        )

        if veg_only or user.diet in ("veg", "jain"):
            dish_query = dish_query.where(
                Dish.veg_type == "veg"
            )

        if jain_only or user.diet == "jain":
            dish_query = dish_query.where(
                Dish.jain_friendly.is_(True)
            )

        if user.diet == "eggetarian":
            dish_query = dish_query.where(
                Dish.veg_type.in_(["veg", "egg"])
            )

        candidate_dishes = db.scalars(dish_query).all()

        safe_dishes = []

        for dish in candidate_dishes:
            try:
                validate_dish_for_user(dish, user)
                safe_dishes.append(dish)
            except HTTPException:
                continue

        if not safe_dishes:
            continue

        eta = calculate_eta(user, restaurant)

        if max_eta is not None and eta > max_eta:
            continue

        results.append({
            "id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "rating": restaurant.rating,
            "price_band": restaurant.price_band,
            "is_open": restaurant.is_open,
            "eta_minutes": eta,
        })

    return {
        "count": len(results),
        "restaurants": results,
    }


@router.get("/api/restaurants/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    restaurant = db.get(Restaurant, restaurant_id)

    if restaurant is None:
        raise HTTPException(404, "Restaurant not found")

    dishes = db.scalars(
        select(Dish)
        .where(Dish.restaurant_id == restaurant_id)
        .order_by(Dish.rating.desc())
    ).all()

    results = []

    for dish in dishes:
        safe = True

        try:
            validate_dish_for_user(dish, user)
        except HTTPException:
            safe = False

        results.append({
            "id": dish.id,
            "restaurant_id": dish.restaurant_id,
            "name": dish.name,
            "veg_type": dish.veg_type,
            "jain_friendly": dish.jain_friendly,
            "spice_level": dish.spice_level,
            "allergens": dish.allergens or [],
            "price": float(dish.price),
            "prep_minutes": dish.prep_minutes,
            "rating": dish.rating,
            "compatible_with_profile": safe,
        })

    return {
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "city": restaurant.city,
        "is_open": restaurant.is_open,
        "dishes": results,
    }


@router.get("/api/cart", response_model=CartResponse)
def view_cart(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    cart = get_active_cart(db, user.id)

    if cart is None:
        return {
            "cart_id": None,
            "items": [],
            "item_count": 0,
            "subtotal": 0,
            "currency": "INR",
        }

    items = get_cart_items(db, cart)
    serialized, count, subtotal = serialize_cart_items(items)

    return {
        "cart_id": cart.id,
        "items": serialized,
        "item_count": count,
        "subtotal": subtotal,
        "currency": "INR",
    }


@router.post("/api/cart/items", response_model=CartResponse)
def add_to_cart(
    data: CartItemCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    dish = db.scalar(
        select(Dish)
        .options(joinedload(Dish.restaurant))
        .where(Dish.id == data.dish_id)
    )

    if dish is None:
        raise HTTPException(404, "Dish not found")

    if not dish.restaurant.is_open:
        raise HTTPException(
            400,
            "This restaurant is currently closed"
        )

    validate_dish_for_user(dish, user)

    cart = get_active_cart(db, user.id, create=True)
    current_items = get_cart_items(db, cart)

    if current_items:
        current_restaurant = current_items[0].dish.restaurant_id

        if current_restaurant != dish.restaurant_id:
            raise HTTPException(
                400,
                "Your cart already contains items from another restaurant. Clear it first.",
            )

    cart_item = db.scalar(
        select(CartItem).where(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish.id,
        )
    )

    if cart_item:
        cart_item.quantity += data.quantity
    else:
        db.add(
            CartItem(
                cart_id=cart.id,
                dish_id=dish.id,
                quantity=data.quantity,
            )
        )

    db.commit()

    items = get_cart_items(db, cart)
    serialized, count, subtotal = serialize_cart_items(items)

    return {
        "cart_id": cart.id,
        "items": serialized,
        "item_count": count,
        "subtotal": subtotal,
        "currency": "INR",
    }


@router.delete("/api/cart/items/{dish_id}", response_model=CartResponse)
def remove_from_cart(
    dish_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    cart = get_active_cart(db, user.id)

    if cart is None:
        raise HTTPException(404, "Cart not found")

    cart_item = db.scalar(
        select(CartItem).where(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish_id,
        )
    )

    if cart_item is None:
        raise HTTPException(
            404,
            "Item not found in your cart"
        )

    db.delete(cart_item)
    db.commit()

    items = get_cart_items(db, cart)
    serialized, count, subtotal = serialize_cart_items(items)

    return {
        "cart_id": cart.id,
        "items": serialized,
        "item_count": count,
        "subtotal": subtotal,
        "currency": "INR",
    }


@router.post("/api/orders/preview")
def preview_order(
    data: OrderPreviewRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return create_order_preview(
        db,
        user,
        data.delivery_address,
        high_value_confirmed=data.high_value_confirmed,
    )


@router.post("/api/orders")
def create_order(
    data: PlaceOrderRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return place_order(
        db,
        user,
        data.confirmation_id
    )


@router.get("/api/orders")
def list_my_orders(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    orders = db.scalars(
        select(Order)
        .options(joinedload(Order.restaurant))
        .where(Order.user_id == user.id)
        .order_by(Order.created_at.desc())
    ).all()

    return {
        "count": len(orders),
        "orders": [
            serialize_order(db, order, user)
            for order in orders
        ],
    }


@router.get("/api/orders/{order_id}")
def track_order(
    order_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    order = db.scalar(
        select(Order)
        .options(joinedload(Order.restaurant))
        .where(
            Order.id == order_id,
            Order.user_id == user.id,
        )
    )

    if order is None:
        raise HTTPException(404, "Order not found")

    return serialize_order(db, order, user)


@router.post("/api/orders/{order_id}/cancel")
def cancel_order(
    order_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    order = db.scalar(
        select(Order).where(
            Order.id == order_id,
            Order.user_id == user.id,
        )
    )

    if order is None:
        raise HTTPException(404, "Order not found")

    if order.status not in ("PLACED", "ACCEPTED"):
        raise HTTPException(
            400,
            f"Order cannot be cancelled when status is {order.status}",
        )

    order.status = "CANCELLED"
    db.commit()

    return {
        "order_id": order.id,
        "status": order.status,
        "message": "Order cancelled successfully",
    }
