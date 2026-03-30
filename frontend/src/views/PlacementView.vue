<template>
  <div class="placement">
    <StatusBar :status="store.status" :player-id="store.playerId" />

    <!-- Waiting after placing: AI game vs human game differ -->
    <div v-if="store.isPlacementDone" class="waiting">
      <template v-if="store.isAiGame">
        <!-- AI game: show spinner while AI places its ships -->
        <div v-if="!store.status?.player2_ships_placed" class="ai-thinking-banner">
          <span class="spinner">⚙️</span>
          <span>AI is placing its ships via MCP…</span>
        </div>
        <p v-else>✅ Both fleets deployed — battle starts now!</p>
      </template>
      <template v-else>
        <!-- Human vs human: show share panel -->
        <p>✅ Ships placed! Waiting for opponent...</p>
        <p class="game-id-display">Game ID: <strong>{{ store.gameId }}</strong></p>
        <p class="hint">Share this ID with your opponent so they can join as Player 2.</p>
        <button class="btn btn-secondary" @click="poll">Refresh</button>
      </template>
    </div>

    <div v-else class="layout">
      <!-- Ship selector sidebar -->
      <div class="sidebar">
        <h3>Place Your Ships</h3>

        <div
          v-for="ship in SHIP_DEFS"
          :key="ship.ship_id"
          class="ship-btn"
          :class="{
            'ship-placed': store.isShipPlaced(ship.ship_id),
            'ship-selected': store.selectedShipId === ship.ship_id,
          }"
          @click="selectShip(ship.ship_id)"
        >
          <div class="ship-label">{{ ship.label }}</div>
          <div class="ship-preview">
            <div
              v-for="i in ship.size"
              :key="i"
              class="ship-cell"
              :class="{ placed: store.isShipPlaced(ship.ship_id) }"
            />
          </div>
          <button
            v-if="store.isShipPlaced(ship.ship_id)"
            class="remove-btn"
            @click.stop="store.removePendingPlacement(ship.ship_id)"
          >
            ✕ Remove
          </button>
        </div>

        <div class="controls">
          <button class="btn btn-orientation" @click="store.toggleOrientation()">
            Rotate: {{ store.orientation === 'horizontal' ? '→ Horizontal' : '↓ Vertical' }}
          </button>
        </div>

        <button
          class="btn btn-confirm"
          :disabled="pendingCount < 3 || confirming"
          @click="confirmPlacement"
        >
          {{ confirming ? 'Placing...' : `Confirm Placement (${pendingCount}/3)` }}
        </button>

        <p v-if="placementError" class="error">{{ placementError }}</p>
      </div>

      <!-- Board -->
      <div class="board-area">
        <h3>Your Board</h3>
        <GameBoard
          :grid="displayGrid"
          mode="placement"
          :preview-cells="previewCells"
          :preview-valid="previewValid"
          @cell-click="onCellClick"
          @cell-hover="onCellHover"
          @mouse-leave="onMouseLeave"
        />
        <p class="board-hint">
          {{ store.selectedShipId ? `Placing ${selectedShipLabel} — click to place` : 'Select a ship from the left' }}
        </p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useGameStore } from '../stores/game'
import GameBoard from '../components/GameBoard.vue'
import StatusBar from '../components/StatusBar.vue'
import { SHIP_DEFS, type CellState } from '../types'

const store = useGameStore()
const router = useRouter()

const confirming = ref(false)
const placementError = ref('')
const hoverCell = ref<[number, number] | null>(null)

let pollInterval: ReturnType<typeof setInterval> | null = null

onMounted(() => {
  if (!store.gameId) {
    router.replace('/')
    return
  }
  store.refreshAll()
  pollInterval = setInterval(checkTransition, 2000)
})

onUnmounted(() => {
  if (pollInterval) clearInterval(pollInterval)
})

async function checkTransition() {
  if (store.isPlacementDone) {
    await store.refreshAll()
    if (store.phase === 'battle') {
      router.push('/game')
    }
  }
}

async function poll() {
  await store.refreshAll()
  if (store.phase === 'battle') router.push('/game')
}

const pendingCount = computed(() => store.pendingPlacements.length)

function selectShip(shipId: string) {
  if (store.isShipPlaced(shipId)) return
  store.selectedShipId = store.selectedShipId === shipId ? null : shipId
}

const selectedShipLabel = computed(() => {
  const def = SHIP_DEFS.find((s) => s.ship_id === store.selectedShipId)
  return def?.label ?? ''
})

const selectedShipSize = computed(() => {
  const def = SHIP_DEFS.find((s) => s.ship_id === store.selectedShipId)
  return def?.size ?? 0
})

function computePreviewPositions(
  row: number,
  col: number,
  size: number,
  orientation: string
): [number, number][] {
  const cells: [number, number][] = []
  for (let i = 0; i < size; i++) {
    if (orientation === 'horizontal') cells.push([row, col + i])
    else cells.push([row + i, col])
  }
  return cells
}

const previewCells = computed<[number, number][]>(() => {
  if (!store.selectedShipId || !hoverCell.value) return []
  const [r, c] = hoverCell.value
  return computePreviewPositions(r, c, selectedShipSize.value, store.orientation)
})

const previewValid = computed(() => {
  if (!previewCells.value.length) return true
  const BOARD_SIZE = 6
  const occupiedByPending = new Set<string>()
  for (const p of store.pendingPlacements) {
    const def = SHIP_DEFS.find((s) => s.ship_id === p.ship_id)!
    const positions = computePreviewPositions(p.row, p.col, def.size, p.orientation)
    positions.forEach(([r, c]) => occupiedByPending.add(`${r},${c}`))
  }
  for (const [r, c] of previewCells.value) {
    if (r < 0 || r >= BOARD_SIZE || c < 0 || c >= BOARD_SIZE) return false
    if (occupiedByPending.has(`${r},${c}`)) return false
  }
  return true
})

// Build the display grid: base own_grid + pending placements overlaid
const displayGrid = computed<CellState[][]>(() => {
  const base: CellState[][] =
    store.myBoard?.own_grid ??
    Array.from({ length: 6 }, () => Array(6).fill('empty') as CellState[])

  const grid = base.map((row) => [...row]) as CellState[][]

  for (const p of store.pendingPlacements) {
    const def = SHIP_DEFS.find((s) => s.ship_id === p.ship_id)!
    const positions = computePreviewPositions(p.row, p.col, def.size, p.orientation)
    for (const [r, c] of positions) {
      if (r >= 0 && r < 6 && c >= 0 && c < 6) grid[r][c] = 'ship'
    }
  }
  return grid
})

function onCellHover(row: number, col: number) {
  hoverCell.value = [row, col]
}

function onMouseLeave() {
  hoverCell.value = null
}

function onCellClick(row: number, col: number) {
  if (!store.selectedShipId) return
  if (store.isShipPlaced(store.selectedShipId)) return
  if (!previewValid.value || previewCells.value.length === 0) return

  store.pendingPlacements.push({
    ship_id: store.selectedShipId,
    row,
    col,
    orientation: store.orientation,
  })
  store.selectedShipId = null
  hoverCell.value = null
}

async function confirmPlacement() {
  confirming.value = true
  placementError.value = ''
  try {
    await store.placeShips()
  } catch (e: unknown) {
    const msg = e instanceof Error ? e.message : String(e)
    try {
      placementError.value = JSON.parse(msg).detail ?? msg
    } catch {
      placementError.value = msg
    }
  } finally {
    confirming.value = false
  }
}
</script>

<style scoped>
.placement {
  max-width: 900px;
  margin: 0 auto;
  padding: 24px 20px;
}

.layout {
  display: flex;
  gap: 40px;
  align-items: flex-start;
}

.sidebar {
  width: 240px;
  flex-shrink: 0;
}

.sidebar h3,
.board-area h3 {
  font-size: 14px;
  font-weight: 700;
  color: #94a3b8;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  margin: 0 0 14px;
}

.ship-btn {
  background: #1e293b;
  border: 2px solid #334155;
  border-radius: 8px;
  padding: 12px;
  margin-bottom: 10px;
  cursor: pointer;
  transition: border-color 0.15s;
}

.ship-btn:hover:not(.ship-placed) {
  border-color: #3b82f6;
}

.ship-selected {
  border-color: #3b82f6 !important;
  background: #1d3461;
}

.ship-placed {
  border-color: #22c55e;
  opacity: 0.85;
  cursor: default;
}

.ship-label {
  font-size: 13px;
  font-weight: 600;
  color: #cbd5e1;
  margin-bottom: 8px;
}

.ship-preview {
  display: flex;
  gap: 3px;
}

.ship-cell {
  width: 20px;
  height: 20px;
  background: #334155;
  border-radius: 3px;
}

.ship-cell.placed {
  background: #22c55e;
}

.remove-btn {
  margin-top: 8px;
  font-size: 11px;
  background: transparent;
  border: 1px solid #475569;
  border-radius: 4px;
  color: #94a3b8;
  padding: 3px 8px;
  cursor: pointer;
}

.remove-btn:hover {
  border-color: #ef4444;
  color: #ef4444;
}

.controls {
  margin: 14px 0;
}

.btn {
  display: block;
  width: 100%;
  padding: 10px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 700;
  cursor: pointer;
  border: none;
  text-align: center;
}

.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-orientation {
  background: #334155;
  color: #f1f5f9;
  margin-bottom: 4px;
}

.btn-orientation:hover {
  background: #475569;
}

.btn-confirm {
  background: #22c55e;
  color: #fff;
}

.btn-confirm:hover:not(:disabled) {
  background: #16a34a;
}

.btn-secondary {
  background: #334155;
  color: #f1f5f9;
  display: inline-block;
  width: auto;
  padding: 8px 20px;
  margin-top: 12px;
}

.error {
  color: #f87171;
  font-size: 12px;
  margin-top: 8px;
}

.board-area {
  flex: 1;
}

.board-hint {
  font-size: 13px;
  color: #64748b;
  margin-top: 12px;
}

.ai-thinking-banner {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  font-size: 16px;
  font-weight: 600;
  color: #a855f7;
  margin-bottom: 12px;
}

.spinner {
  display: inline-block;
  animation: spin 1.2s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to   { transform: rotate(360deg); }
}

.waiting {
  text-align: center;
  padding: 40px;
  background: #1e293b;
  border-radius: 12px;
  border: 1px solid #334155;
}

.waiting p {
  color: #94a3b8;
  margin-bottom: 8px;
}

.game-id-display {
  font-size: 18px;
  color: #f1f5f9 !important;
}

.game-id-display strong {
  color: #3b82f6;
  font-family: monospace;
}

.hint {
  font-size: 13px !important;
  color: #64748b !important;
}
</style>
