import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type {
  GameStatus,
  BoardView,
  ShipPlacement,
  PlayerId,
  FireResult,
} from '../types'

export const useGameStore = defineStore('game', () => {
  const gameId = ref<string | null>(null)
  const playerId = ref<PlayerId>('player1')
  const status = ref<GameStatus | null>(null)
  const myBoard = ref<BoardView | null>(null)

  // Placement state
  const pendingPlacements = ref<ShipPlacement[]>([])
  const selectedShipId = ref<string | null>(null)
  const orientation = ref<'horizontal' | 'vertical'>('horizontal')

  // Last fire result for feedback
  const lastFireResult = ref<FireResult | null>(null)

  const isMyTurn = computed(
    () => status.value?.current_turn === playerId.value
  )
  const phase = computed(() => status.value?.phase ?? null)
  const isAiGame = computed(() => status.value?.ai_mode ?? false)
  const isAiThinking = computed(
    () =>
      isAiGame.value &&
      status.value?.phase === 'battle' &&
      status.value?.current_turn === 'player2'
  )
  const isPlacementDone = computed(() =>
    playerId.value === 'player1'
      ? status.value?.player1_ships_placed ?? false
      : status.value?.player2_ships_placed ?? false
  )

  async function createGame(aiMode = false): Promise<void> {
    const res = await fetch('/api/games', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ai_mode: aiMode }),
    })
    if (!res.ok) throw new Error(await res.text())
    const data = await res.json()
    gameId.value = data.game_id
    playerId.value = 'player1'
    pendingPlacements.value = []
    selectedShipId.value = null
    status.value = null
    myBoard.value = null
    lastFireResult.value = null

    // If AI mode: trigger the AI player via the nginx proxy (fire-and-forget)
    if (aiMode && data.game_id) {
      fetch(`/ai-player/play/${data.game_id}`, { method: 'POST' }).catch(
        (e) => console.warn('[AI] Could not start AI player:', e)
      )
    }
  }

  async function joinGame(id: string, pid: PlayerId): Promise<void> {
    gameId.value = id
    playerId.value = pid
    pendingPlacements.value = []
    selectedShipId.value = null
    lastFireResult.value = null
    await refreshAll()
  }

  async function placeShips(): Promise<void> {
    if (!gameId.value) return
    const res = await fetch(`/api/games/${gameId.value}/place`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        player_id: playerId.value,
        placements: pendingPlacements.value,
      }),
    })
    if (!res.ok) throw new Error(await res.text())
    pendingPlacements.value = []
    selectedShipId.value = null
    await refreshAll()
  }

  async function fireShot(row: number, col: number): Promise<FireResult> {
    if (!gameId.value) throw new Error('No active game')
    const res = await fetch(`/api/games/${gameId.value}/fire`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ player_id: playerId.value, row, col }),
    })
    if (!res.ok) throw new Error(await res.text())
    const result: FireResult = await res.json()
    lastFireResult.value = result
    await refreshAll()
    return result
  }

  async function refreshAll(): Promise<void> {
    if (!gameId.value) return
    const [statusRes, boardRes] = await Promise.all([
      fetch(`/api/games/${gameId.value}`),
      fetch(`/api/games/${gameId.value}/board/${playerId.value}`),
    ])
    if (statusRes.ok) status.value = await statusRes.json()
    if (boardRes.ok) myBoard.value = await boardRes.json()
  }

  function toggleOrientation(): void {
    orientation.value = orientation.value === 'horizontal' ? 'vertical' : 'horizontal'
  }

  function isShipPlaced(shipId: string): boolean {
    return pendingPlacements.value.some((p) => p.ship_id === shipId)
  }

  function removePendingPlacement(shipId: string): void {
    pendingPlacements.value = pendingPlacements.value.filter(
      (p) => p.ship_id !== shipId
    )
  }

  return {
    gameId,
    playerId,
    status,
    myBoard,
    pendingPlacements,
    selectedShipId,
    orientation,
    lastFireResult,
    isMyTurn,
    phase,
    isAiGame,
    isAiThinking,
    isPlacementDone,
    createGame,
    joinGame,
    placeShips,
    fireShot,
    refreshAll,
    toggleOrientation,
    isShipPlaced,
    removePendingPlacement,
  }
})
