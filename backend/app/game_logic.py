from __future__ import annotations
from .models import (
    BOARD_SIZE,
    SHIP_SIZES,
    CellState,
    Orientation,
    GamePhase,
    Ship,
    PlayerBoard,
    GameState,
    ShipPlacement,
    FireResponse,
)


def _compute_positions(
    row: int, col: int, size: int, orientation: Orientation
) -> list[tuple[int, int]]:
    if orientation == Orientation.HORIZONTAL:
        return [(row, col + i) for i in range(size)]
    return [(row + i, col) for i in range(size)]


def _validate_positions(
    positions: list[tuple[int, int]],
    existing_ships: list[Ship],
) -> None:
    occupied = {pos for ship in existing_ships for pos in ship.positions}
    for r, c in positions:
        if not (0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE):
            raise ValueError(f"Position ({r},{c}) is out of bounds")
        if (r, c) in occupied:
            raise ValueError(f"Position ({r},{c}) overlaps an existing ship")


def apply_placements(board: PlayerBoard, placements: list[ShipPlacement]) -> None:
    """Validate and commit all ship placements atomically."""
    if board.ships_placed:
        raise ValueError("Ships have already been placed for this player")

    required = set(SHIP_SIZES.keys())
    provided = {p.ship_id for p in placements}
    if provided != required:
        missing = required - provided
        extra = provided - required
        msg = []
        if missing:
            msg.append(f"missing: {missing}")
        if extra:
            msg.append(f"unknown: {extra}")
        raise ValueError(f"Must place exactly {required}. {', '.join(msg)}")

    new_ships: list[Ship] = []
    for placement in placements:
        size = SHIP_SIZES[placement.ship_id]
        positions = _compute_positions(placement.row, placement.col, size, placement.orientation)
        _validate_positions(positions, new_ships)
        new_ships.append(
            Ship(ship_id=placement.ship_id, size=size, positions=positions)
        )

    board.ships = new_ships
    for ship in new_ships:
        for r, c in ship.positions:
            board.own_grid[r][c] = CellState.SHIP
    board.ships_placed = True


def process_fire(
    game: GameState, attacker_id: str, row: int, col: int
) -> FireResponse:
    """Apply a shot and return the result. Mutates game state in place."""
    if game.phase != GamePhase.BATTLE:
        raise ValueError(f"Game is not in battle phase (current: {game.phase})")
    if game.current_turn != attacker_id:
        raise ValueError(f"It is not {attacker_id}'s turn")

    defender_id = "player2" if attacker_id == "player1" else "player1"
    defender_board = game.boards[defender_id]
    attacker_board = game.boards[attacker_id]

    if attacker_board.attack_grid[row][col] != CellState.EMPTY:
        raise ValueError(f"Cell ({row},{col}) has already been targeted")

    hit_ship: Ship | None = None
    for ship in defender_board.ships:
        if (row, col) in ship.positions:
            hit_ship = ship
            break

    if hit_ship is not None:
        hit_ship.hits.add((row, col))
        defender_board.own_grid[row][col] = CellState.HIT
        attacker_board.attack_grid[row][col] = CellState.HIT
        result = "sunk" if hit_ship.is_sunk else "hit"
    else:
        defender_board.own_grid[row][col] = CellState.MISS
        attacker_board.attack_grid[row][col] = CellState.MISS
        result = "miss"

    # Check win condition
    all_sunk = all(s.is_sunk for s in defender_board.ships)
    if all_sunk:
        game.phase = GamePhase.FINISHED
        game.winner = attacker_id
        game.current_turn = None
    else:
        # Turn always switches after a shot
        game.current_turn = defender_id

    return FireResponse(
        result=result,
        sunk_ship_id=hit_ship.ship_id if (hit_ship is not None and hit_ship.is_sunk) else None,
        game_over=all_sunk,
        winner=game.winner,
        next_turn=game.current_turn,
    )
