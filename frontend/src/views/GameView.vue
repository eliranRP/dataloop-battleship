<template>
  <div class="game">
    <StatusBar :status="store.status" :player-id="store.playerId" />

    <!-- Flash message -->
    <div v-if="flash" class="flash" :class="flashClass">{{ flash }}</div>

    <!-- Ship status -->
    <div class="ship-status">
      <div class="ship-list">
        <span class="ship-status-label">Your ships:</span>
        <span
          v-for="ship in myShips"
          :key="ship.ship_id"
          class="ship-badge"
          :class="{ sunk: ship.is_sunk }"
        >
          {{ shipLabel(ship.ship_id) }} {{ ship.is_sunk ? '✗' : '✓' }}
        </span>
      </div>
      <div class="ship-list">
        <span class="ship-status-label">Enemy ships sunk:</span>
        <span class="score">
          {{ opponentSunk }}/{{ totalShips }}
        </span>
      </div>
    </div>

    <div class="boards">
      <!-- Own board -->
      <div class="board-section">
        <h3>Your Board</h3>
        <p class="board-sub">Defend</p>
        <GameBoard
          :grid="ownGrid"
          mode="own"
          :clickable="false"
        />
      </div>

      <!-- Attack board -->
      <div class="board-section">
        <h3>Opponent's Board</h3>
        <p class="board-sub">
          <template v-if="store.isMyTurn">Click to fire!</template>
          <template v-else-if="store.isAiThinking">
            <span class="ai-thinking">⚙️ AI is thinking…</span>
          </template>
          <template v-else>Waiting for opponent…</template>
        </p>
        <GameBoard
          :grid="attackGrid"
          mode="attack"
          :clickable="store.isMyTurn && store.phase === 'battle'"
          @cell-click="onFire"
        />
      </div>
    </div>

    <!-- Game over panel -->
    <div v-if="store.phase === 'finished'" class="game-over">
      <p class="game-over-title">
        {{ store.status?.winner === store.playerId ? '🏆 Victory!' : '💀 Defeat!' }}
      </p>
      <button class="btn" @click="goHome">Play Again</button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useGameStore } from '../stores/game'
import GameBoard from '../components/GameBoard.vue'
import StatusBar from '../components/StatusBar.vue'
import type { CellState } from '../types'

const EMPTY_GRID: CellState[][] = Array.from({ length: 6 }, () =>
  Array(6).fill('empty') as CellState[]
)
const SHIP_LABELS: Record<string, string> = {
  ship_2: 'Destroyer(2)',
  ship_3: 'Cruiser(3)',
  ship_4: 'Battleship(4)',
}
const TOTAL_SHIPS = 3

const store = useGameStore()
const router = useRouter()

const flash = ref('')
const flashClass = ref('')
let flashTimer: ReturnType<typeof setTimeout> | null = null
let pollInterval: ReturnType<typeof setInterval> | null = null

onMounted(() => {
  if (!store.gameId) {
    router.replace('/')
    return
  }
  store.refreshAll()
  // Poll so Player 1 sees Player 2's shots on their own board
  pollInterval = setInterval(() => store.refreshAll(), 2000)
})

onUnmounted(() => {
  if (pollInterval) clearInterval(pollInterval)
  if (flashTimer) clearTimeout(flashTimer)
})

const ownGrid = computed(() => store.myBoard?.own_grid ?? EMPTY_GRID)
const attackGrid = computed(() => store.myBoard?.attack_grid ?? EMPTY_GRID)
const myShips = computed(() => store.myBoard?.ships ?? [])
const totalShips = TOTAL_SHIPS
const opponentSunk = computed(() => {
  const s = store.status
  if (!s) return 0
  const opponentRemaining =
    store.playerId === 'player1' ? s.player2_ships_remaining : s.player1_ships_remaining
  return TOTAL_SHIPS - opponentRemaining
})

function shipLabel(shipId: string): string {
  return SHIP_LABELS[shipId] ?? shipId
}

function showFlash(msg: string, type: 'hit' | 'miss' | 'sunk' | 'error') {
  flash.value = msg
  flashClass.value = `flash-${type}`
  if (flashTimer) clearTimeout(flashTimer)
  flashTimer = setTimeout(() => {
    flash.value = ''
  }, 2500)
}

async function onFire(row: number, col: number) {
  try {
    const result = await store.fireShot(row, col)
    if (result.result === 'sunk') {
      showFlash(`💥 Sunk ${SHIP_LABELS[result.sunk_ship_id ?? ''] ?? 'ship'}!`, 'sunk')
    } else if (result.result === 'hit') {
      showFlash('🔥 Hit!', 'hit')
    } else {
      showFlash('💧 Miss', 'miss')
    }
  } catch (e: unknown) {
    const msg = e instanceof Error ? e.message : String(e)
    showFlash(msg, 'error')
  }
}

function goHome() {
  router.push('/')
}
</script>

<style scoped>
.game {
  max-width: 900px;
  margin: 0 auto;
  padding: 24px 20px;
}

.flash {
  text-align: center;
  padding: 10px 20px;
  border-radius: 8px;
  font-size: 16px;
  font-weight: 700;
  margin-bottom: 16px;
  transition: opacity 0.3s;
}

.flash-hit { background: #7f1d1d; color: #fca5a5; }
.flash-miss { background: #1e293b; color: #94a3b8; }
.flash-sunk { background: #431407; color: #fdba74; }
.flash-error { background: #450a0a; color: #fca5a5; }

.ship-status {
  display: flex;
  justify-content: space-between;
  background: #1e293b;
  border: 1px solid #334155;
  border-radius: 8px;
  padding: 12px 16px;
  margin-bottom: 24px;
  font-size: 13px;
}

.ship-list {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.ship-status-label {
  color: #64748b;
  font-weight: 600;
}

.ship-badge {
  background: #334155;
  color: #94a3b8;
  border-radius: 4px;
  padding: 3px 8px;
  font-size: 12px;
  font-weight: 600;
}

.ship-badge.sunk {
  background: #450a0a;
  color: #f87171;
  text-decoration: line-through;
}

.score {
  font-size: 18px;
  font-weight: 800;
  color: #3b82f6;
}

.boards {
  display: flex;
  gap: 48px;
  justify-content: center;
  flex-wrap: wrap;
}

.board-section {
  text-align: center;
}

.board-section h3 {
  font-size: 14px;
  font-weight: 700;
  color: #94a3b8;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  margin: 0 0 4px;
}

.board-sub {
  font-size: 12px;
  color: #475569;
  margin: 0 0 12px;
  min-height: 18px;
}

.ai-thinking {
  color: #a855f7;
  font-weight: 600;
  animation: pulse 1.4s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.45; }
}

.game-over {
  text-align: center;
  margin-top: 32px;
  padding: 32px;
  background: #1e293b;
  border-radius: 12px;
  border: 1px solid #334155;
}

.game-over-title {
  font-size: 32px;
  font-weight: 800;
  color: #f1f5f9;
  margin-bottom: 20px;
}

.btn {
  padding: 12px 32px;
  background: #3b82f6;
  color: #fff;
  border: none;
  border-radius: 8px;
  font-size: 15px;
  font-weight: 700;
  cursor: pointer;
}

.btn:hover {
  background: #2563eb;
}
</style>
