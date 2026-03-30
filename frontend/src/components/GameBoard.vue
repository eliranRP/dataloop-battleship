<template>
  <div class="board-wrapper">
    <div class="board">
      <!-- Column labels -->
      <div class="corner"></div>
      <div v-for="c in BOARD_SIZE" :key="`col-${c}`" class="label col-label">
        {{ c - 1 }}
      </div>

      <template v-for="r in BOARD_SIZE" :key="`row-${r}`">
        <!-- Row label -->
        <div class="label row-label">{{ String.fromCharCode(64 + r) }}</div>

        <!-- Cells -->
        <div
          v-for="c in BOARD_SIZE"
          :key="`${r}-${c}`"
          class="cell"
          :class="cellClass(r - 1, c - 1)"
          @click="onCellClick(r - 1, c - 1)"
          @mouseenter="onCellHover(r - 1, c - 1)"
          @mouseleave="onMouseLeave"
        >
          <span v-if="cellState(r - 1, c - 1) === 'miss'" class="dot">·</span>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { CellState } from '../types'

const BOARD_SIZE = 6

interface Props {
  grid: CellState[][]
  mode: 'own' | 'attack' | 'placement'
  previewCells?: [number, number][]
  previewValid?: boolean
  clickable?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  previewCells: () => [],
  previewValid: true,
  clickable: true,
})

const emit = defineEmits<{
  cellClick: [row: number, col: number]
  cellHover: [row: number, col: number]
  mouseLeave: []
}>()

function cellState(row: number, col: number): CellState {
  return props.grid[row]?.[col] ?? 'empty'
}

const previewSet = computed(() => {
  const s = new Set<string>()
  for (const [r, c] of props.previewCells) {
    s.add(`${r},${c}`)
  }
  return s
})

function isPreview(row: number, col: number): boolean {
  return previewSet.value.has(`${row},${col}`)
}

function cellClass(row: number, col: number): Record<string, boolean> {
  const state = cellState(row, col)
  const preview = isPreview(row, col)

  return {
    'cell-empty': state === 'empty' && !preview,
    'cell-ship': state === 'ship',
    'cell-hit': state === 'hit',
    'cell-miss': state === 'miss',
    'cell-preview-valid': preview && props.previewValid,
    'cell-preview-invalid': preview && !props.previewValid,
    'cell-clickable':
      props.clickable &&
      (props.mode === 'attack'
        ? state === 'empty'
        : props.mode === 'placement'),
  }
}

function onCellClick(row: number, col: number): void {
  if (!props.clickable) return
  emit('cellClick', row, col)
}

function onCellHover(row: number, col: number): void {
  emit('cellHover', row, col)
}

function onMouseLeave(): void {
  emit('mouseLeave')
}
</script>

<style scoped>
.board-wrapper {
  display: inline-block;
}

.board {
  display: grid;
  grid-template-columns: 24px repeat(6, 44px);
  grid-template-rows: 24px repeat(6, 44px);
  gap: 3px;
  user-select: none;
}

.corner,
.label {
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
  color: #64748b;
}

.cell {
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background-color 0.1s, transform 0.1s;
  cursor: default;
}

.cell-empty {
  background: #1e293b;
  border: 1px solid #334155;
}

.cell-ship {
  background: #3b82f6;
  border: 1px solid #2563eb;
}

.cell-hit {
  background: #ef4444;
  border: 1px solid #dc2626;
}

.cell-miss {
  background: #475569;
  border: 1px solid #64748b;
}

.cell-preview-valid {
  background: #22c55e;
  border: 1px solid #16a34a;
  opacity: 0.8;
}

.cell-preview-invalid {
  background: #ef4444;
  border: 1px solid #dc2626;
  opacity: 0.8;
}

.cell-clickable {
  cursor: pointer;
}

.cell-clickable.cell-empty:hover {
  background: #334155;
  transform: scale(1.05);
}

.dot {
  font-size: 20px;
  color: #94a3b8;
  line-height: 1;
}
</style>
