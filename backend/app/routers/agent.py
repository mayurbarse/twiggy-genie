
from fastapi import APIRouter, Depends, Header, HTTPException
import traceback

from app.models import User
from app.security import get_current_user
from app.schemas.agent import AgentChatRequest, AgentChatResponse
from app.services.agent import chat_with_genie


router = APIRouter(prefix="/api/agent", tags=["Genie AI Agent"])


@router.post("/chat", response_model=AgentChatResponse)
async def genie_chat(
    data: AgentChatRequest,
    authorization: str = Header(...),
    user: User = Depends(get_current_user),
):
    if not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=401,
            detail="Bearer token required",
        )

    access_token = authorization.split(" ", 1)[1].strip()

    if not access_token:
        raise HTTPException(
            status_code=401,
            detail="Bearer token is empty",
        )

    history = [
        item.model_dump()
        for item in data.history
    ]

    profile = {
        "city": user.city,
        "diet": user.diet,
        "allergens": user.allergens or [],
        "budget": float(user.default_budget or 500),
        "delivery_address": user.address or "",
    }

    try:
        return await chat_with_genie(
            message=data.message,
            history=history,
            access_token=access_token,
            user_profile=profile,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except Exception:
        print("\n========== GENIE AGENT ERROR ==========")
        print(traceback.format_exc())

        raise HTTPException(
            status_code=502,
            detail="Genie could not process your request. Check backend terminal.",
        )
