"""
Battleship MCP Tool Server

Exposes game actions as MCP tools over Streamable HTTP transport.
All tools proxy to the FastAPI backend via httpx.
"""
from __future__ import annotations
import json
import os
import httpx
from mcp.server.fastmcp import FastMCP

BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8000")

mcp = FastMCP("battleship-mcp", host="0.0.0.0", port=8001)


async def _call(method: str, path: str, **kwargs) -> str:
    async with httpx.AsyncClient(base_url=BACKEND_URL, timeout=10.0) as client:
        func = getattr(client, method)
        resp = await func(path, **kwargs)
        resp.raise_for_status()
        return resp.text


@mcp.tool()
async def create_game() -> str:
    """Create a new Battleship game. Returns a game_id used in all subsequent calls."""
    return await _call("post", "/api/games")


@mcp.tool()
async def place_ships(
    game_id: str,
    player_id: str,
    placements: list[dict],
) -> str:
    """
    Place all three ships for a player during the placement phase.

    Args:
        game_id:   The game ID returned by create_game.
        player_id: "player1" or "player2".
        placements: List of 3 dicts, each with keys:
                    - ship_id: "ship_2" | "ship_3" | "ship_4"
                    - row: int 0-5
                    - col: int 0-5
                    - orientation: "horizontal" | "vertical"

    Example placements:
        [
          {"ship_id": "ship_2", "row": 0, "col": 0, "orientation": "horizontal"},
          {"ship_id": "ship_3", "row": 2, "col": 1, "orientation": "vertical"},
          {"ship_id": "ship_4", "row": 5, "col": 0, "orientation": "horizontal"}
        ]
    """
    body = {"player_id": player_id, "placements": placements}
    return await _call("post", f"/api/games/{game_id}/place", json=body)


@mcp.tool()
async def fire_shot(
    game_id: str,
    player_id: str,
    row: int,
    col: int,
) -> str:
    """
    Fire a shot at the opponent's board.

    Args:
        game_id:   The game ID.
        player_id: The player firing ("player1" or "player2"). Must be the current turn.
        row:       Target row (0-5).
        col:       Target column (0-5).

    Returns JSON with: result ("hit"|"miss"|"sunk"), sunk_ship_id, game_over, winner, next_turn.
    """
    body = {"player_id": player_id, "row": row, "col": col}
    return await _call("post", f"/api/games/{game_id}/fire", json=body)


@mcp.tool()
async def get_game_status(game_id: str) -> str:
    """
    Get the current game status: phase, whose turn it is, remaining ship counts.

    Args:
        game_id: The game ID.
    """
    return await _call("get", f"/api/games/{game_id}")


@mcp.tool()
async def get_board(game_id: str, player_id: str) -> str:
    """
    Get a player's board view.

    Returns:
      - own_grid: 6x6 showing your ships, hits on you, misses on you
      - attack_grid: 6x6 showing only your hits/misses on the opponent (no ship positions)
      - ships: list of your ships with sunk status

    Args:
        game_id:   The game ID.
        player_id: "player1" or "player2" — only see your own ships.
    """
    return await _call("get", f"/api/games/{game_id}/board/{player_id}")


if __name__ == "__main__":
    import uvicorn
    app = mcp.streamable_http_app()
    uvicorn.run(app, host="0.0.0.0", port=8001)
