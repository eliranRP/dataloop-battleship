from __future__ import annotations
import uuid
from fastapi import APIRouter, HTTPException, Request

from ..models import (
    GameState,
    PlayerBoard,
    GamePhase,
    CreateGameRequest,
    PlaceShipsRequest,
    PlaceShipsResponse,
    FireRequest,
    FireResponse,
    BoardView,
    ShipSummary,
    GameStatusResponse,
    CreateGameResponse,
)
from ..game_logic import apply_placements, process_fire

router = APIRouter()


def _get_game(request: Request, game_id: str) -> GameState:
    game = request.app.state.games.get(game_id)
    if game is None:
        raise HTTPException(status_code=404, detail=f"Game '{game_id}' not found")
    return game


@router.post("/games", response_model=CreateGameResponse, status_code=201)
def create_game(request: Request, body: CreateGameRequest = CreateGameRequest()) -> CreateGameResponse:
    game_id = uuid.uuid4().hex
    game = GameState(
        game_id=game_id,
        ai_mode=body.ai_mode,
        boards={
            "player1": PlayerBoard(player_id="player1"),
            "player2": PlayerBoard(player_id="player2"),
        },
    )
    request.app.state.games[game_id] = game
    return CreateGameResponse(game_id=game_id, ai_mode=body.ai_mode)


@router.get("/games/{game_id}", response_model=GameStatusResponse)
def get_game_status(game_id: str, request: Request) -> GameStatusResponse:
    game = _get_game(request, game_id)
    return GameStatusResponse(
        game_id=game.game_id,
        phase=game.phase,
        current_turn=game.current_turn,
        winner=game.winner,
        player1_ships_remaining=game.boards["player1"].ships_remaining(),
        player2_ships_remaining=game.boards["player2"].ships_remaining(),
        player1_ships_placed=game.boards["player1"].ships_placed,
        player2_ships_placed=game.boards["player2"].ships_placed,
        ai_mode=game.ai_mode,
    )


@router.post("/games/{game_id}/place", response_model=PlaceShipsResponse, status_code=200)
def place_ships(game_id: str, body: PlaceShipsRequest, request: Request) -> PlaceShipsResponse:
    game = _get_game(request, game_id)

    if game.phase != GamePhase.PLACEMENT:
        raise HTTPException(status_code=400, detail="Ships can only be placed during the placement phase")

    board = game.boards[body.player_id]
    try:
        apply_placements(board, body.placements)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    # Transition to battle when both players have placed
    if all(b.ships_placed for b in game.boards.values()):
        game.phase = GamePhase.BATTLE
        game.current_turn = "player1"

    return PlaceShipsResponse(phase=game.phase)


@router.post("/games/{game_id}/fire", response_model=FireResponse)
def fire(game_id: str, body: FireRequest, request: Request) -> FireResponse:
    game = _get_game(request, game_id)

    if body.player_id not in game.boards:
        raise HTTPException(status_code=400, detail=f"Unknown player '{body.player_id}'")

    try:
        result = process_fire(game, body.player_id, body.row, body.col)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    return result


@router.get("/games/{game_id}/board/{player_id}", response_model=BoardView)
def get_board(game_id: str, player_id: str, request: Request) -> BoardView:
    game = _get_game(request, game_id)

    if player_id not in game.boards:
        raise HTTPException(status_code=404, detail=f"Unknown player '{player_id}'")

    board = game.boards[player_id]
    return BoardView(
        own_grid=board.own_grid,
        attack_grid=board.attack_grid,
        ships_placed=board.ships_placed,
        ships=[
            ShipSummary(ship_id=s.ship_id, size=s.size, is_sunk=s.is_sunk)
            for s in board.ships
        ],
    )
