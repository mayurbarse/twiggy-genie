
from pydantic import BaseModel, Field


class CartItemCreate(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=20)


class CartItemResponse(BaseModel):
    dish_id: str
    dish_name: str
    restaurant_id: str
    restaurant_name: str
    quantity: int
    unit_price: float
    subtotal: float


class CartResponse(BaseModel):
    cart_id: int | None
    items: list[CartItemResponse]
    item_count: int
    subtotal: float
    currency: str = "INR"


class OrderPreviewRequest(BaseModel):
    delivery_address: str | None = None
    high_value_confirmed: bool = False


class OrderPreviewResponse(BaseModel):
    restaurant_id: str
    restaurant_name: str
    items: list[CartItemResponse]
    subtotal: float
    delivery_fee: float
    total: float
    currency: str = "INR"
    confirmation_id: str
    expires_in_seconds: int


class PlaceOrderRequest(BaseModel):
    confirmation_id: str


class OrderResponse(BaseModel):
    order_id: int
    restaurant_id: str
    restaurant_name: str
    status: str
    items: list[CartItemResponse]
    total_amount: float
    delivery_address: str
    created_at: str
    estimated_delivery_minutes: int | None = None


class RestaurantResponse(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    rating: float
    price_band: int
    is_open: bool
    eta_minutes: int


class DishResponse(BaseModel):
    id: str
    restaurant_id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: float
    prep_minutes: int
    rating: float
