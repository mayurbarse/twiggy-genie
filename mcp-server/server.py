
import os
import re
import asyncio
from contextvars import ContextVar
from pathlib import Path

import httpx
import uvicorn
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from starlette.responses import JSONResponse


# --------------------------------------------------
# Configuration
# --------------------------------------------------

load_dotenv(Path(__file__).with_name(".env"))

BACKEND_URL = os.getenv(
    "BACKEND_URL",
    "http://127.0.0.1:8000"
).rstrip("/")

MCP_HOST = os.getenv("MCP_HOST", "0.0.0.0")
MCP_PORT = int(os.getenv("PORT", os.getenv("MCP_PORT", "8001")))

user_token = ContextVar("user_token", default=None)

mcp = FastMCP("Twiggy Genie")


# --------------------------------------------------
# Authentication middleware
# --------------------------------------------------

class BearerAuthMiddleware:

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))

        authorization = headers.get(
            b"authorization", b""
        ).decode("utf-8")

        parts = authorization.split(None, 1)

        if len(parts) != 2 or parts[0].lower() != "bearer":
            response = JSONResponse(
                {"detail": "A valid bearer token is required"},
                status_code=401
            )
            await response(scope, receive, send)
            return

        token = parts[1].strip()

        if not token:
            response = JSONResponse(
                {"detail": "Bearer token is empty"},
                status_code=401
            )
            await response(scope, receive, send)
            return

        context_token = user_token.set(token)

        try:
            await self.app(scope, receive, send)
        finally:
            user_token.reset(context_token)


# --------------------------------------------------
# Backend API helper
# --------------------------------------------------

async def backend_request(
    method: str,
    endpoint: str,
    params: dict | None = None,
    body: dict | None = None
):
    token = user_token.get()

    if not token:
        raise RuntimeError("Authentication token is missing")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with httpx.AsyncClient(
        base_url=BACKEND_URL,
        timeout=30.0
    ) as client:

        response = await client.request(
            method=method,
            url=endpoint,
            headers=headers,
            params=params,
            json=body
        )

        if response.is_error:
            raise RuntimeError(
                f"Backend error {response.status_code}: "
                f"{response.text}"
            )

        if response.status_code == 204:
            return {"success": True}

        return response.json()


# --------------------------------------------------
# MCP TOOL 1: Search restaurants and dishes
# --------------------------------------------------

@mcp.tool()
async def search_restaurants(
    cuisine: str | None = None,
    veg_only: bool = False,
    jain_only: bool = False,
    min_rating: float | None = None,
    max_price_band: int | None = None,
    max_eta: int | None = None,
    city: str | None = None,
    dish_name: str | None = None,
    spicy_only: bool = False,
    max_dish_price: float | None = None
) -> dict:
    """
    Search restaurants by city, cuisine, dietary preference,
    rating, restaurant price category and delivery ETA.

    dish_name searches for a particular menu item.

    spicy_only returns dishes with spice_level >= 3.

    max_price_band is a restaurant price category.
    max_dish_price is the maximum individual dish price in INR.

    Closed restaurants and profile-incompatible dishes
    are excluded from the results.
    """

    # Treat generic spice descriptions as filters,
    # not literal dish names.
    if dish_name:
        spice_pattern = (
            r"\b(spicy|spicier|hot|extra\s+spicy)\b"
        )

        if re.search(spice_pattern, dish_name, re.IGNORECASE):
            spicy_only = True

            dish_name = re.sub(
                spice_pattern,
                " ",
                dish_name,
                flags=re.IGNORECASE
            )

            dish_name = " ".join(dish_name.split()).strip()

            if not dish_name:
                dish_name = None

    # Remove dietary descriptors from the search phrase.
    # Dietary restrictions are enforced separately by veg_only/jain_only.
    if dish_name:
        dish_name = re.sub(
            r"\b(?:non[- ]?vegetarian|non[- ]?veg|vegetarian|veg)\b",
            " ",
            dish_name,
            flags=re.IGNORECASE
        )
        dish_name = " ".join(dish_name.split()).strip() or None

    params = {
        "cuisine": cuisine,
        "veg_only": veg_only,
        "jain_only": jain_only,
        "min_rating": min_rating,
        "max_price": max_price_band,
        "max_eta": max_eta,
        "city": city,
    }

    params = {
        key: value
        for key, value in params.items()
        if value is not None
    }

    result = await backend_request(
        "GET",
        "/api/restaurants",
        params=params
    )

    restaurants = result.get("restaurants", [])

    # Always exclude closed restaurants.
    restaurants = [
        restaurant
        for restaurant in restaurants
        if restaurant.get("is_open") is True
    ]

    # Return open restaurants directly when no menu filtering is needed.
    if (
        not dish_name
        and not spicy_only
        and max_dish_price is None
    ):
        return {
            **result,
            "count": len(restaurants),
            "restaurants": restaurants,
        }

    if not restaurants:
        return {
            "count": 0,
            "dish_search": dish_name,
            "spicy_only": spicy_only,
            "max_dish_price": max_dish_price,
            "restaurants": [],
            "message": "No open restaurants matched the supplied filters."
        }

    # Match all meaningful words in the requested dish name.
    search_words = [
        word.lower()
        for word in dish_name.split()
        if len(word) > 1
    ] if dish_name else []

    semaphore = asyncio.Semaphore(8)

    async def find_matching_dishes(restaurant):

        async with semaphore:
            try:
                menu = await backend_request(
                    "GET",
                    f"/api/restaurants/{restaurant['id']}/menu"
                )

                matching_dishes = []

                for dish in menu.get("dishes", []):

                    dish_words = dish["name"].lower()

                    # Apply dish-name matching.
                    if search_words and not all(
                        word in dish_words
                        for word in search_words
                    ):
                        continue

                    # Apply maximum dish price.
                    if max_dish_price is not None:
                        if float(dish["price"]) > max_dish_price:
                            continue

                    # Spice level 3 or higher is considered spicy.
                    if spicy_only and (
                        dish.get("spice_level") or 0
                    ) < 3:
                        continue

                    # Preserve backend diet and allergen compatibility.
                    if not dish.get(
                        "compatible_with_profile", False
                    ):
                        continue

                    matching_dishes.append({
                        "id": dish["id"],
                        "name": dish["name"],
                        "price": dish["price"],
                        "veg_type": dish["veg_type"],
                        "allergens": dish.get("allergens", []),
                        "spice_level": dish.get("spice_level"),
                        "rating": dish.get("rating"),
                        "compatible_with_profile": True,
                    })

                if not matching_dishes:
                    return None

                return {
                    "id": restaurant["id"],
                    "name": restaurant["name"],
                    "city": restaurant["city"],
                    "cuisine": restaurant["cuisine"],
                    "rating": restaurant["rating"],
                    "price_band": restaurant["price_band"],
                    "is_open": restaurant["is_open"],
                    "eta_minutes": restaurant["eta_minutes"],
                    "matching_dishes": matching_dishes[:5],
                }

            except Exception:
                return None

    matches = await asyncio.gather(
        *[
            find_matching_dishes(restaurant)
            for restaurant in restaurants
        ]
    )

    matches = [
        item for item in matches
        if item is not None
    ]

    return {
        "count": len(matches),
        "dish_search": dish_name,
        "spicy_only": spicy_only,
        "max_dish_price": max_dish_price,
        "restaurants": matches[:10],
        "message": (
            "Only open restaurants with matching, "
            "profile-compatible dishes are returned."
        )
    }


# --------------------------------------------------
# MCP TOOL 2: Get restaurant menu
# --------------------------------------------------

@mcp.tool()
async def get_menu(restaurant_id: str) -> dict:
    """Get a restaurant's menu with prices and dietary compatibility."""

    return await backend_request(
        "GET",
        f"/api/restaurants/{restaurant_id}/menu"
    )


# --------------------------------------------------
# MCP TOOL 3: Add item to cart
# --------------------------------------------------

@mcp.tool()
async def add_to_cart(
    dish_id: str,
    quantity: int = 1
) -> dict:
    """Add a compatible dish to the authenticated user's cart.
    Quantity must be between 1 and 20."""

    if quantity < 1 or quantity > 20:
        raise ValueError("Quantity must be between 1 and 20")

    return await backend_request(
        "POST",
        "/api/cart/items",
        body={
            "dish_id": dish_id,
            "quantity": quantity
        }
    )


# --------------------------------------------------
# MCP TOOL 4: View cart
# --------------------------------------------------

@mcp.tool()
async def view_cart() -> dict:
    """View the authenticated user's current shopping cart."""

    return await backend_request(
        "GET",
        "/api/cart"
    )


# --------------------------------------------------
# MCP TOOL 5: Preview order
# --------------------------------------------------

@mcp.tool()
async def preview_order(
    delivery_address: str | None = None,
    high_value_confirmed: bool = False
) -> dict:
    """
    Preview cart items, delivery fee and final total.

    For orders above INR 2000, high_value_confirmed must remain
    false until the user explicitly agrees to the additional
    high-value confirmation.
    """

    return await backend_request(
        "POST",
        "/api/orders/preview",
        body={
            "delivery_address": delivery_address,
            "high_value_confirmed": high_value_confirmed
        }
    )


# --------------------------------------------------
# MCP TOOL 6: Place order
# --------------------------------------------------

@mcp.tool()
async def place_order(confirmation_id: str) -> dict:
    """
    Place an order using a valid, unused and unexpired
    confirmation ID returned by preview_order.

    Never call without the user's explicit approval.
    """

    if not confirmation_id or not confirmation_id.strip():
        raise ValueError("Confirmation ID is required")

    return await backend_request(
        "POST",
        "/api/orders",
        body={
            "confirmation_id": confirmation_id
        }
    )


# --------------------------------------------------
# MCP TOOL 7: Track order
# --------------------------------------------------

@mcp.tool()
async def track_order(order_id: int) -> dict:
    """Track an order belonging to the authenticated user."""

    return await backend_request(
        "GET",
        f"/api/orders/{order_id}"
    )


# --------------------------------------------------
# MCP TOOL 8: Cancel order
# --------------------------------------------------

@mcp.tool()
async def cancel_order(order_id: int) -> dict:
    """Cancel an eligible order belonging to the authenticated user."""

    return await backend_request(
        "POST",
        f"/api/orders/{order_id}/cancel"
    )


# --------------------------------------------------
# Start MCP server
# --------------------------------------------------

app = BearerAuthMiddleware(
    mcp.streamable_http_app()
)


if __name__ == "__main__":
    print("Starting Twiggy Genie MCP Server...")
    print(f"MCP endpoint: http://{MCP_HOST}:{MCP_PORT}/mcp")
    print(f"Backend API: {BACKEND_URL}")

    uvicorn.run(
        app,
        host=MCP_HOST,
        port=MCP_PORT
    )
