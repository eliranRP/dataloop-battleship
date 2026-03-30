# Battleship

A full-stack Battleship game with a FastAPI backend, MCP tool server, Vue 3 frontend, and an AI player — all containerised with Docker Compose.

## Quick Start

```bash
docker compose up --build
```

Then open **http://localhost:3000**.

| Service | URL | Description |
|---------|-----|-------------|
| Frontend | http://localhost:3000 | Vue 3 game UI |
| Backend API | http://localhost:8000 | FastAPI REST API |
| API Docs | http://localhost:8000/docs | Interactive Swagger UI |
| MCP Server | http://localhost:8001/mcp | MCP Streamable HTTP endpoint |
| AI Player | http://localhost:8002 | AI agent service |

---

## How to Play

### Human vs Human

1. **Player 1** opens http://localhost:3000, selects **👤 vs Human**, and clicks **Create Game**. Note the Game ID shown after placing ships.
2. **Player 2** opens the same URL in a second tab or browser, pastes the Game ID, selects *Player 2*, and clicks **Join**.
3. Both players place their 3 ships on the grid and click **Confirm Placement**.
4. The battle phase begins — Player 1 goes first. Click the opponent's grid to fire.
5. Hits are red, misses are grey. First to sink all 3 enemy ships wins.

### Human vs AI

1. Select **🤖 vs AI** on the home screen and click **Play vs AI**.
2. Place your 3 ships and click **Confirm Placement**.
3. The AI agent automatically places its ships via the MCP server and begins playing as Player 2.
4. Take turns firing — the AI uses a Hunt/Target strategy with checkerboard scanning.

---

## Architecture

```
Browser
  │
  ▼
┌─────────────────────────────────────────────────────┐
│                   Docker network                    │
│                                                     │
│  ┌───────────────┐   /api/*    ┌─────────────────┐  │
│  │   Frontend    │ ──────────▶ │    Backend      │  │
│  │  Vue 3 + nginx│             │    FastAPI      │  │
│  │   port 80     │             │    port 8000    │  │
│  └───────────────┘             └────────┬────────┘  │
│  exposed: 3000                          │ httpx      │
│                                         ▼            │
│  ┌───────────────┐             ┌─────────────────┐  │
│  │  AI Player    │  MCP tools  │   MCP Server    │  │
│  │  FastAPI      │ ──────────▶ │   FastMCP       │  │
│  │  port 8002    │             │   port 8001     │  │
│  └───────────────┘             └─────────────────┘  │
│  exposed: 8002                  exposed: 8001        │
└─────────────────────────────────────────────────────┘
```

- **Frontend**: Vue 3 + Pinia + Vue Router, served by nginx. Proxies `/api/*` to the backend and `/ai-player/*` to the AI player service via Docker DNS.
- **Backend**: FastAPI with pure in-memory state (`dict[game_id, GameState]`). No database required.
- **MCP Server**: `FastMCP` over Streamable HTTP. Exposes 5 tools that proxy to the REST API, enabling an AI agent to play the game programmatically.
- **AI Player**: A FastAPI service that implements the Hunt/Target strategy, playing exclusively through the MCP server (never calls the backend directly).

---

## REST API

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/games` | Create a new game (`{"ai_mode": false}`) |
| `GET` | `/api/games/{id}` | Game status (phase, turn, ship counts) |
| `POST` | `/api/games/{id}/place` | Place all 3 ships for a player |
| `POST` | `/api/games/{id}/fire` | Fire a shot at the opponent |
| `GET` | `/api/games/{id}/board/{player_id}` | Board view (own grid + attack grid) |
| `GET` | `/api/health` | Health check |

Full interactive docs at **http://localhost:8000/docs**.

---

## MCP Tools

The MCP server at `http://localhost:8001/mcp` exposes these tools over the Streamable HTTP transport:

| Tool | Arguments | Description |
|------|-----------|-------------|
| `create_game` | — | Create a new game |
| `place_ships` | `game_id`, `player_id`, `placements` | Place all 3 ships for a player |
| `fire_shot` | `game_id`, `player_id`, `row`, `col` | Fire at a cell |
| `get_game_status` | `game_id` | Phase, turn, remaining ship counts |
| `get_board` | `game_id`, `player_id` | Own grid + attack grid |

### Example: AI agent via MCP (Python)

```python
import httpx, json

MCP = "http://localhost:8001/mcp"

# 1. Initialize MCP session
resp = httpx.post(MCP, json={
    "jsonrpc": "2.0", "id": 1, "method": "initialize",
    "params": {
        "protocolVersion": "2024-11-05",
        "capabilities": {},
        "clientInfo": {"name": "my-agent", "version": "1.0"},
    },
}, headers={"Accept": "application/json, text/event-stream"})
session_id = resp.headers["mcp-session-id"]

# 2. Call a tool
def call_tool(name, args):
    r = httpx.post(MCP, json={
        "jsonrpc": "2.0", "id": 2, "method": "tools/call",
        "params": {"name": name, "arguments": args},
    }, headers={
        "Accept": "application/json, text/event-stream",
        "Mcp-Session-Id": session_id,
    })
    for line in r.text.splitlines():
        if line.startswith("data:"):
            rpc = json.loads(line[5:])
            return json.loads(rpc["result"]["content"][0]["text"])

# 3. Create a game and place ships
result = call_tool("create_game", {})
game_id = result["game_id"]

call_tool("place_ships", {
    "game_id": game_id, "player_id": "player1",
    "placements": [
        {"ship_id": "ship_4", "row": 0, "col": 0, "orientation": "horizontal"},
        {"ship_id": "ship_3", "row": 2, "col": 0, "orientation": "horizontal"},
        {"ship_id": "ship_2", "row": 4, "col": 0, "orientation": "horizontal"},
    ],
})
```

---

## Game Rules

- **Board**: 6×6 grid
- **Ships**: Battleship (4), Cruiser (3), Destroyer (2) — all 3 must be placed
- Ships may be horizontal or vertical; no overlapping; must be entirely within bounds
- Turn order: Player 1 fires first; turns alternate after every shot regardless of outcome
- A player **never** sees opponent ship positions — only hits/misses they caused (enforced structurally via two separate grids)
- Win condition: sink all 3 opponent ships
