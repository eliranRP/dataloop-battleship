from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .models import GameState
from .routes.games import router as games_router

app = FastAPI(title="Battleship API", version="1.0.0")

# In-memory game store: game_id → GameState
app.state.games: dict[str, GameState] = {}

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(games_router, prefix="/api")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}
