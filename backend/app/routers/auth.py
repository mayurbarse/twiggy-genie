
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.auth import (
    SignupRequest,
    LoginRequest,
    EvalTokenRequest,
    TokenResponse,
    EvalTokenResponse,
    UserResponse,
)
from app.security import (
    hash_password,
    verify_password,
    create_access_token,
)


router = APIRouter(prefix="/api", tags=["Authentication"])


@router.post(
    "/auth/signup",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def signup(
    data: SignupRequest,
    db: Session = Depends(get_db),
):
    existing_user = db.scalar(
        select(User).where(User.email == data.email)
    )

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists",
        )

    user = User(
        name=data.name,
        email=data.email,
        password_hash=hash_password(data.password),
        address=data.address,
        city=data.city,
        latitude=data.latitude,
        longitude=data.longitude,
        diet=data.diet,
        allergens=data.allergens,
        default_budget=data.default_budget,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


@router.post("/auth/login", response_model=TokenResponse)
def login(
    data: LoginRequest,
    db: Session = Depends(get_db),
):
    user = db.scalar(
        select(User).where(User.email == data.email)
    )

    if (
        user is None
        or user.password_hash is None
        or not verify_password(data.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="This account is inactive",
        )

    token = create_access_token(user.id)

    return {
        "access_token": token,
        "token_type": "bearer",
    }


@router.post("/eval/token", response_model=EvalTokenResponse)
def create_eval_token(
    data: EvalTokenRequest,
    db: Session = Depends(get_db),
):
    """
    Creates a fresh isolated user for each evaluation request.
    The returned token can be used as a Bearer token.
    """

    user = User(
        name="Evaluation User",
        email=None,
        password_hash=None,
        city=data.city,
        diet=data.diet,
        allergens=data.allergens,
        default_budget=data.budget,
        is_active=True,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id)

    return {"token": token}
