<template>
  <div class="status-bar" :class="barClass">
    <span class="status-icon">{{ icon }}</span>
    <span class="status-text">{{ message }}</span>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { GameStatus, PlayerId } from '../types'

const props = defineProps<{
  status: GameStatus | null
  playerId: PlayerId
}>()

const message = computed(() => {
  const s = props.status
  if (!s) return 'Waiting for game...'

  if (s.phase === 'placement') {
    const myPlaced =
      props.playerId === 'player1' ? s.player1_ships_placed : s.player2_ships_placed
    const opponentPlaced =
      props.playerId === 'player1' ? s.player2_ships_placed : s.player1_ships_placed
    if (myPlaced && !opponentPlaced) return 'Ships placed — waiting for opponent...'
    if (!myPlaced) return 'Place your 3 ships on the board'
    return 'Both players placing ships...'
  }

  if (s.phase === 'finished') {
    return s.winner === props.playerId ? '🎉 You win!' : '💀 You lose!'
  }

  // battle phase
  if (s.current_turn === props.playerId) {
    return "Your turn — click the opponent's grid to fire!"
  }
  return "Opponent's turn — wait..."
})

const icon = computed(() => {
  const s = props.status
  if (!s || s.phase === 'placement') return '⚓'
  if (s.phase === 'finished') return s.winner === props.playerId ? '🏆' : '💣'
  return s.current_turn === props.playerId ? '🎯' : '⏳'
})

const barClass = computed(() => {
  const s = props.status
  if (!s) return 'bar-neutral'
  if (s.phase === 'finished')
    return s.winner === props.playerId ? 'bar-win' : 'bar-lose'
  if (s.phase === 'battle' && s.current_turn === props.playerId) return 'bar-active'
  return 'bar-neutral'
})
</script>

<style scoped>
.status-bar {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 20px;
  border-radius: 8px;
  font-size: 15px;
  font-weight: 600;
  margin-bottom: 24px;
  transition: background 0.3s;
}

.status-icon {
  font-size: 20px;
}

.bar-neutral {
  background: #1e293b;
  color: #94a3b8;
  border: 1px solid #334155;
}

.bar-active {
  background: #1d4ed8;
  color: #fff;
  border: 1px solid #3b82f6;
}

.bar-win {
  background: #14532d;
  color: #86efac;
  border: 1px solid #22c55e;
}

.bar-lose {
  background: #450a0a;
  color: #fca5a5;
  border: 1px solid #ef4444;
}
</style>
