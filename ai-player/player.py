"""
Battleship AI Player Service

Plays as Player 2 exclusively through the MCP server (Streamable HTTP).
Uses Hunt/Target strategy with checkerboard scanning pattern.

Flow:
  POST /play/{game_id}  →  spawns background loop  →  monitors game via MCP
  Placement phase: randomly places all 3 ships (after a short delay)
  Battle phase: fires using Hunt/Target when current_turn == "player2"
"""
from __future__ import annotations

import asyncio
import collections
import json
import logging
import os
import random

import httpx
from fastapi import BackgroundTasks, FastAPI

logging.basicConfig(level=logging.INFO, format="%(asctime)s [AI] %(message)s")
logger = logging.getLogger(__name__)

MCP_URL = os.getenv("MCP_URL", "http://mcp-server:8001/mcp")
BOARD_SIZE = 6
SHIP_CONFIGS = [("ship_4", 4), ("ship_3", 3), ("ship_2", 2)]


# ---------------------------------------------------------------------------
# MCP Streamable HTTP client
# ---------------------------------------------------------------------------

def _parse_sse(body: str) -> dict:
    """
    Parse an SSE text/event-stream response body.
    The MCP server wraps JSON-RPC responses as:
        event: message
        data: {"jsonrpc":"2.0","id":N,"result":{"content":[{"type":"text","text":"..."}]}}
    We extract the inner JSON from content[0].text.
    """
    for line in body.strip().splitlines():
        if line.startswith("data:"):
            try:
                rpc = json.loads(line[5:].strip())
                contents = rpc.get("result", {}).get("content", [])
                if contents and contents[0].get("type") == "text":
                    return json.loads(contents[0]["text"])
            except (json.JSONDecodeError, KeyError, IndexError):
                pass
    return {}


async def _mcp_init() -> str:
    """
    Perform the MCP initialize handshake.
    Returns the Mcp-Session-Id header value, which must be sent on all
    subsequent requests in the same session.
    """
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(
            MCP_URL,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
            },
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "battleship-ai-player", "version": "1.0"},
                },
            },
        )
        session_id: str = resp.headers.get("mcp-session-id", "")

        if session_id:
            # MCP spec: client must send initialized notification after handshake
            try:
                await client.post(
                    MCP_URL,
                    headers={
                        "Content-Type": "application/json",
                        "Mcp-Session-Id": session_id,
                    },
                    json={"jsonrpc": "2.0", "method": "notifications/initialized"},
                )
            except Exception:
                pass  # best-effort

        return session_id


async def _call_tool(session_id: str, tool_name: str, args: dict) -> dict:
    """Call an MCP tool and return the parsed game-domain JSON result."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(
            MCP_URL,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
                "Mcp-Session-Id": session_id,
            },
            json={
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {"name": tool_name, "arguments": args},
            },
        )
        return _parse_sse(resp.text)


# ---------------------------------------------------------------------------
# Ship placement — random valid layout
# ---------------------------------------------------------------------------

def _random_placements() -> list[dict]:
    occupied: set[tuple[int, int]] = set()
    result: list[dict] = []

    for ship_id, size in SHIP_CONFIGS:
        while True:
            orientation = random.choice(["horizontal", "vertical"])
            if orientation == "horizontal":
                row = random.randint(0, BOARD_SIZE - 1)
                col = random.randint(0, BOARD_SIZE - size)
                cells = [(row, col + i) for i in range(size)]
            else:
                row = random.randint(0, BOARD_SIZE - size)
                col = random.randint(0, BOARD_SIZE - 1)
                cells = [(row + i, col) for i in range(size)]

            if not any(c in occupied for c in cells):
                occupied.update(cells)
                result.append({
                    "ship_id": ship_id,
                    "row": cells[0][0],
                    "col": cells[0][1],
                    "orientation": orientation,
                })
                break

    return result


# ---------------------------------------------------------------------------
# Hunt / Target firing strategy
# ---------------------------------------------------------------------------

class HuntTarget:
    """
    Hunt phase  — fire on a checkerboard pattern (guarantees hitting any
                  ship of size ≥ 2 while minimising wasted shots).
    Target phase — once a hit is recorded, concentrate on adjacent cells
                  until the ship is sunk, then resume hunting.
    """

    def __init__(self) -> None:
        self.fired: set[tuple[int, int]] = set()
        self.targets: collections.deque[tuple[int, int]] = collections.deque()

    def pick(self) -> tuple[int, int]:
        # Drain target queue first (O(1) popleft via deque)
        while self.targets:
            cell = self.targets.popleft()
            if cell not in self.fired:
                return cell

        # Checkerboard hunt: (r+c) % 2 == 0
        pool = [
            (r, c)
            for r in range(BOARD_SIZE)
            for c in range(BOARD_SIZE)
            if (r, c) not in self.fired and (r + c) % 2 == 0
        ]
        if not pool:
            # Fall back to any remaining cell
            pool = [
                (r, c)
                for r in range(BOARD_SIZE)
                for c in range(BOARD_SIZE)
                if (r, c) not in self.fired
            ]
        return random.choice(pool)

    def record(self, row: int, col: int, result: str) -> None:
        self.fired.add((row, col))
        if result in ("hit", "sunk"):
            for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                nr, nc = row + dr, col + dc
                if (
                    0 <= nr < BOARD_SIZE
                    and 0 <= nc < BOARD_SIZE
                    and (nr, nc) not in self.fired
                    and (nr, nc) not in self.targets
                ):
                    self.targets.append((nr, nc))  # O(1) append


# ---------------------------------------------------------------------------
# Main game loop (runs as a background task)
# ---------------------------------------------------------------------------

async def _ai_loop(game_id: str) -> None:
    logger.info("Starting for game %s", game_id)

    # Retry connecting to MCP server (it may still be starting up)
    session_id = ""
    for attempt in range(10):
        try:
            session_id = await _mcp_init()
            if session_id:
                break
        except Exception as exc:
            logger.warning("MCP init attempt %d/10 failed: %s", attempt + 1, exc)
            await asyncio.sleep(2.0)

    if not session_id:
        logger.error("Could not connect to MCP server — aborting game %s", game_id)
        return

    logger.info("MCP session %s... ready", session_id[:12])

    ships_placed = False
    strategy = HuntTarget()

    for tick in range(600):  # safety cap: ~10 minutes
        await asyncio.sleep(1.0)

        try:
            status = await _call_tool(session_id, "get_game_status", {"game_id": game_id})
        except Exception as exc:
            logger.warning("Status poll error (tick %d): %s", tick, exc)
            continue

        phase = status.get("phase")
        if not phase:
            continue

        # ── Game over ──────────────────────────────────────────────────────
        if phase == "finished":
            winner = status.get("winner", "unknown")
            logger.info("Game %s finished. Winner: %s", game_id, winner)
            break

        # ── Placement phase ────────────────────────────────────────────────
        if phase == "placement" and not ships_placed and not status.get("player2_ships_placed"):
            await asyncio.sleep(1.5)  # simulate deliberation time
            placements = _random_placements()
            res = await _call_tool(session_id, "place_ships", {
                "game_id": game_id,
                "player_id": "player2",
                "placements": placements,
            })
            logger.info("Ships placed → %s", res.get("status", res))
            ships_placed = True

        # ── Battle phase ───────────────────────────────────────────────────
        elif phase == "battle" and status.get("current_turn") == "player2":
            await asyncio.sleep(1.2)  # thinking pause (makes it feel natural)
            row, col = strategy.pick()
            res = await _call_tool(session_id, "fire_shot", {
                "game_id": game_id,
                "player_id": "player2",
                "row": row,
                "col": col,
            })
            outcome = res.get("result", "miss")
            strategy.record(row, col, outcome)
            logger.info("Fired (%d,%d) → %s", row, col, outcome)

    logger.info("Loop ended for game %s", game_id)


# ---------------------------------------------------------------------------
# FastAPI service
# ---------------------------------------------------------------------------

app = FastAPI(title="Battleship AI Player", version="1.0.0")


@app.post("/play/{game_id}", status_code=202)
async def start_ai_player(game_id: str, background_tasks: BackgroundTasks) -> dict:
    """
    Trigger the AI player for a game.
    Returns immediately (202 Accepted); the loop runs in the background.
    """
    background_tasks.add_task(_ai_loop, game_id)
    return {"status": "started", "game_id": game_id}


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
