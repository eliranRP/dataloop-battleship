<template>
  <div class="home">
    <h1 class="title">⚓ Battleship</h1>
    <p class="subtitle">6×6 · 3 ships · 2 players</p>

    <div class="card">
      <h2>New Game</h2>

      <!-- Opponent mode toggle -->
      <div class="mode-toggle">
        <button
          class="mode-btn"
          :class="{ active: !vsAi }"
          @click="vsAi = false"
        >
          👤 vs Human
        </button>
        <button
          class="mode-btn"
          :class="{ active: vsAi }"
          @click="vsAi = true"
        >
          🤖 vs AI
        </button>
      </div>

      <p class="hint">
        <template v-if="vsAi">
          You play as Player 1. The AI agent will play as Player 2 via the MCP server.
        </template>
        <template v-else>
          Creates a fresh game. Share the Game ID with your opponent.
        </template>
      </p>

      <button class="btn btn-primary" :disabled="loading" @click="handleCreate">
        {{ loading ? 'Creating...' : vsAi ? 'Play vs AI' : 'Create Game' }}
      </button>
    </div>

    <div class="divider">or</div>

    <div class="card">
      <h2>Join Game</h2>
      <div class="field">
        <label>Game ID</label>
        <input v-model="joinId" placeholder="Paste game ID here" />
      </div>
      <div class="field">
        <label>Play as</label>
        <div class="radio-group">
          <label>
            <input v-model="joinAs" type="radio" value="player1" /> Player 1
          </label>
          <label>
            <input v-model="joinAs" type="radio" value="player2" /> Player 2
          </label>
        </div>
      </div>
      <button
        class="btn btn-secondary"
        :disabled="!joinId.trim() || loading"
        @click="handleJoin"
      >
        Join
      </button>
    </div>

    <p v-if="error" class="error">{{ error }}</p>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useGameStore } from '../stores/game'
import type { PlayerId } from '../types'

const router = useRouter()
const store = useGameStore()

const loading = ref(false)
const error = ref('')
const vsAi = ref(false)
const joinId = ref('')
const joinAs = ref<PlayerId>('player2')

async function handleCreate() {
  loading.value = true
  error.value = ''
  try {
    await store.createGame(vsAi.value)
    await router.push('/placement')
  } catch (e: unknown) {
    error.value = e instanceof Error ? e.message : 'Failed to create game'
  } finally {
    loading.value = false
  }
}

async function handleJoin() {
  loading.value = true
  error.value = ''
  try {
    await store.joinGame(joinId.value.trim(), joinAs.value)
    const phase = store.status?.phase
    if (phase === 'battle' || phase === 'finished') {
      await router.push('/game')
    } else {
      await router.push('/placement')
    }
  } catch (e: unknown) {
    error.value = e instanceof Error ? e.message : 'Failed to join game'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.home {
  max-width: 480px;
  margin: 0 auto;
  padding: 40px 20px;
  text-align: center;
}

.title {
  font-size: 48px;
  font-weight: 800;
  color: #f1f5f9;
  margin: 0 0 8px;
}

.subtitle {
  color: #64748b;
  font-size: 16px;
  margin-bottom: 36px;
}

.card {
  background: #1e293b;
  border: 1px solid #334155;
  border-radius: 12px;
  padding: 24px;
  margin-bottom: 16px;
  text-align: left;
}

.card h2 {
  font-size: 18px;
  font-weight: 700;
  color: #f1f5f9;
  margin: 0 0 8px;
}

.mode-toggle {
  display: flex;
  gap: 0;
  margin-bottom: 14px;
  border: 1px solid #334155;
  border-radius: 8px;
  overflow: hidden;
}

.mode-btn {
  flex: 1;
  padding: 9px 0;
  background: transparent;
  border: none;
  color: #64748b;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s;
}

.mode-btn.active {
  background: #1d4ed8;
  color: #fff;
}

.mode-btn:not(.active):hover {
  background: #1e293b;
  color: #94a3b8;
}

.hint {
  font-size: 13px;
  color: #64748b;
  margin-bottom: 16px;
}

.divider {
  color: #475569;
  font-size: 14px;
  margin: 8px 0;
  position: relative;
}

.field {
  margin-bottom: 14px;
}

.field label {
  display: block;
  font-size: 13px;
  font-weight: 600;
  color: #94a3b8;
  margin-bottom: 6px;
}

.field input[type='text'],
.field input:not([type='radio']) {
  width: 100%;
  box-sizing: border-box;
  background: #0f172a;
  border: 1px solid #334155;
  border-radius: 6px;
  padding: 8px 12px;
  color: #f1f5f9;
  font-size: 14px;
  outline: none;
}

.field input:focus {
  border-color: #3b82f6;
}

.radio-group {
  display: flex;
  gap: 20px;
  color: #cbd5e1;
  font-size: 14px;
}

.radio-group label {
  display: flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  font-weight: normal;
  color: #cbd5e1;
}

.btn {
  padding: 10px 24px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 700;
  cursor: pointer;
  border: none;
  transition: opacity 0.15s;
}

.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-primary {
  background: #3b82f6;
  color: #fff;
  width: 100%;
}

.btn-primary:hover:not(:disabled) {
  background: #2563eb;
}

.btn-secondary {
  background: #334155;
  color: #f1f5f9;
  width: 100%;
}

.btn-secondary:hover:not(:disabled) {
  background: #475569;
}

.error {
  color: #f87171;
  font-size: 13px;
  margin-top: 12px;
}
</style>
