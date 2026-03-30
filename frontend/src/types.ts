export type CellState = 'empty' | 'ship' | 'hit' | 'miss'
export type GamePhase = 'placement' | 'battle' | 'finished'
export type Orientation = 'horizontal' | 'vertical'
export type PlayerId = 'player1' | 'player2'

export interface ShipPlacement {
  ship_id: string
  row: number
  col: number
  orientation: Orientation
}

export interface ShipSummary {
  ship_id: string
  size: number
  is_sunk: boolean
}

export interface BoardView {
  own_grid: CellState[][]
  attack_grid: CellState[][]
  ships_placed: boolean
  ships: ShipSummary[]
}

export interface GameStatus {
  game_id: string
  phase: GamePhase
  current_turn: PlayerId | null
  winner: PlayerId | null
  player1_ships_remaining: number
  player2_ships_remaining: number
  player1_ships_placed: boolean
  player2_ships_placed: boolean
  ai_mode: boolean
}

export interface FireResult {
  result: 'hit' | 'miss' | 'sunk'
  sunk_ship_id: string | null
  game_over: boolean
  winner: PlayerId | null
  next_turn: PlayerId | null
}

export const SHIP_DEFS: { ship_id: string; size: number; label: string }[] = [
  { ship_id: 'ship_4', size: 4, label: 'Battleship (4)' },
  { ship_id: 'ship_3', size: 3, label: 'Cruiser (3)' },
  { ship_id: 'ship_2', size: 2, label: 'Destroyer (2)' },
]
