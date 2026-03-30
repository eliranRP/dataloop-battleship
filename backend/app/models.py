from __future__ import annotations
from enum import Enum
from typing import Literal, Optional
from pydantic import BaseModel, Field


BOARD_SIZE = 6
SHIP_SIZES: dict[str, int] = {"ship_2": 2, "ship_3": 3, "ship_4": 4}


class CellState(str, Enum):
    EMPTY = "empty"
    SHIP = "ship"
    HIT = "hit"
    MISS = "miss"


class Orientation(str, Enum):
    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"


class GamePhase(str, Enum):
    PLACEMENT = "placement"
    BATTLE = "battle"
    FINISHED = "finished"


# ---------------------------------------------------------------------------
# Internal state (not exposed directly via API)
# ---------------------------------------------------------------------------

class Ship(BaseModel):
    ship_id: str
    size: int
    positions: list[tuple[int, int]]
    hits: set[tuple[int, int]] = Field(default_factory=set)

    model_config = {"arbitrary_types_allowed": True}

    @property
    def is_sunk(self) -> bool:
        return len(self.hits) >= self.size


class PlayerBoard(BaseModel):
    player_id: str
    ships: list[Ship] = Field(default_factory=list)
    own_grid: list[list[CellState]] = Field(
        default_factory=lambda: [[CellState.EMPTY] * BOARD_SIZE for _ in range(BOARD_SIZE)]
    )
    attack_grid: list[list[CellState]] = Field(
        default_factory=lambda: [[CellState.EMPTY] * BOARD_SIZE for _ in range(BOARD_SIZE)]
    )
    ships_placed: bool = False

    def ships_remaining(self) -> int:
        return sum(1 for s in self.ships if not s.is_sunk)


class GameState(BaseModel):
    game_id: str
    phase: GamePhase = GamePhase.PLACEMENT
    boards: dict[str, PlayerBoard] = Field(default_factory=dict)
    current_turn: Optional[str] = None
    winner: Optional[str] = None
    ai_mode: bool = False  # True when Player 2 is the AI agent


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------

class ShipPlacement(BaseModel):
    ship_id: str
    row: int = Field(ge=0, le=BOARD_SIZE - 1)
    col: int = Field(ge=0, le=BOARD_SIZE - 1)
    orientation: Orientation


class PlaceShipsRequest(BaseModel):
    player_id: Literal["player1", "player2"]
    placements: list[ShipPlacement]


class FireRequest(BaseModel):
    player_id: Literal["player1", "player2"]
    row: int = Field(ge=0, le=BOARD_SIZE - 1)
    col: int = Field(ge=0, le=BOARD_SIZE - 1)


class ShipSummary(BaseModel):
    ship_id: str
    size: int
    is_sunk: bool


class BoardView(BaseModel):
    own_grid: list[list[CellState]]
    attack_grid: list[list[CellState]]
    ships_placed: bool
    ships: list[ShipSummary]


class PlaceShipsResponse(BaseModel):
    status: Literal["ok"] = "ok"
    phase: GamePhase


class FireResponse(BaseModel):
    result: Literal["hit", "miss", "sunk"]
    sunk_ship_id: Optional[str] = None
    game_over: bool
    winner: Optional[Literal["player1", "player2"]] = None
    next_turn: Optional[Literal["player1", "player2"]] = None


class CreateGameRequest(BaseModel):
    ai_mode: bool = False


class GameStatusResponse(BaseModel):
    game_id: str
    phase: GamePhase
    current_turn: Optional[str] = None
    winner: Optional[str] = None
    player1_ships_remaining: int
    player2_ships_remaining: int
    player1_ships_placed: bool
    player2_ships_placed: bool
    ai_mode: bool = False


class CreateGameResponse(BaseModel):
    game_id: str
    player1_id: str = "player1"
    player2_id: str = "player2"
    ai_mode: bool = False
