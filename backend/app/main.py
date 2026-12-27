
import asyncio
import os
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers.agent import router as agent_router
from app.routers.auth import router as auth_router
from app.routers.users import router as users_router
from app.routers.commerce import router as commerce_router
from app.services.order_simulator import advance_orders


async def order_simulator_loop():
    while True:
        await asyncio.to_thread(advance_orders)
        await asyncio.sleep(5)


@asynccontextmanager
async def lifespan(app: FastAPI):
    simulator_task = asyncio.create_task(order_simulator_loop())

    yield

    simulator_task.cancel()

    with suppress(asyncio.CancelledError):
        await simulator_task


app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform with MCP integration",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS configuration for Vercel frontend
frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        frontend_url,
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Authentication and user profile
app.include_router(auth_router)
app.include_router(users_router)

# Restaurant, cart and order APIs
app.include_router(commerce_router)

# Genie AI Agent
app.include_router(agent_router)


@app.get("/")
def root():
    return {
        "message": "Twiggy Genie API is running",
        "status": "healthy",
    }


@app.get("/health")
def health_check():
    return {"status": "ok"}
