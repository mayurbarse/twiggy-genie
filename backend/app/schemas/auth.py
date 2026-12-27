
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, ConfigDict


DietType = Literal["veg", "nonveg", "jain", "eggetarian"]


class SignupRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    address: str = Field(min_length=5, max_length=500)
    city: str = Field(min_length=2, max_length=100)
    diet: DietType = "veg"
    allergens: list[str] = Field(default_factory=list)
    default_budget: int = Field(default=500, gt=0)
    latitude: float | None = None
    longitude: float | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class EvalTokenRequest(BaseModel):
    diet: DietType = "veg"
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(min_length=2, max_length=100)
    budget: int = Field(default=500, gt=0)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class EvalTokenResponse(BaseModel):
    token: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str | None
    email: str | None
    address: str | None
    city: str
    latitude: float | None
    longitude: float | None
    diet: str
    allergens: list
    default_budget: int
    is_active: bool


class ProfileUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    address: str | None = Field(default=None, max_length=500)
    city: str | None = Field(default=None, min_length=2, max_length=100)
    diet: DietType | None = None
    allergens: list[str] | None = None
    default_budget: int | None = Field(default=None, gt=0)
    latitude: float | None = None
    longitude: float | None = None
