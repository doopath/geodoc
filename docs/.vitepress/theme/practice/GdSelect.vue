<script setup>
import { ref, computed, nextTick, onMounted, onBeforeUnmount, useId } from 'vue'

const props = defineProps({
  modelValue: { default: null },
  // [{ value, label }]; the option's value is emitted as-is on choose.
  options: { type: Array, required: true },
  // id of the visible caption; trigger accessible name = caption + chosen value.
  labelledBy: { type: String, default: '' },
})
const emit = defineEmits(['update:modelValue'])

const root = ref(null)
const list = ref(null)
const trigger = ref(null)
const open = ref(false)
const uid = useId()
const valueId = `${uid}-value`

const selectedLabel = computed(
  () => props.options.find((o) => o.value === props.modelValue)?.label ?? '',
)

function openList() {
  if (open.value) return
  open.value = true
  // Focus lands on the chosen option (first if none matches), keyboard model
  // of a listbox popup: focus lives inside the popup until close.
  nextTick(() => {
    const items = list.value?.querySelectorAll('[role="option"]')
    const sel = props.options.findIndex((o) => o.value === props.modelValue)
    items?.[sel < 0 ? 0 : sel]?.focus()
  })
}

function closeList(focusTrigger = true) {
  open.value = false
  if (focusTrigger) trigger.value?.focus()
}

function choose(o) {
  emit('update:modelValue', o.value)
  closeList()
}

function toggle() {
  open.value ? closeList() : openList()
}

function onListKeydown(e) {
  const items = [...e.currentTarget.querySelectorAll('[role="option"]')]
  const cur = items.indexOf(e.target)
  switch (e.key) {
    case 'ArrowDown':
      e.preventDefault()
      items[Math.min(cur + 1, items.length - 1)]?.focus()
      break
    case 'ArrowUp':
      e.preventDefault()
      items[Math.max(cur - 1, 0)]?.focus()
      break
    case 'Home':
      e.preventDefault()
      items[0]?.focus()
      break
    case 'End':
      e.preventDefault()
      items[items.length - 1]?.focus()
      break
    case 'Enter':
    case ' ':
      e.preventDefault()
      if (cur >= 0) choose(props.options[cur])
      break
    case 'Escape':
      e.preventDefault()
      closeList()
      break
    case 'Tab':
      // Close without refocusing: the browser moves focus on to the next control.
      open.value = false
      break
  }
}

function onDocPointerDown(e) {
  if (open.value && !root.value?.contains(e.target)) open.value = false
}

onMounted(() => document.addEventListener('pointerdown', onDocPointerDown))
onBeforeUnmount(() => document.removeEventListener('pointerdown', onDocPointerDown))
</script>

<template>
  <div ref="root" class="gd-select" :class="{ open }">
    <button
      ref="trigger"
      type="button"
      class="gd-select-trigger"
      :aria-labelledby="`${labelledBy} ${valueId}`.trim()"
      aria-haspopup="listbox"
      :aria-expanded="open"
      @click="toggle"
      @keydown.down.prevent="openList"
      @keydown.up.prevent="openList"
    >
      <span class="gd-select-value" :id="valueId">{{ selectedLabel }}</span>
      <svg
        class="gd-select-chevron"
        viewBox="0 0 24 24"
        width="14"
        height="14"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      >
        <path d="m6 9 6 6 6-6" />
      </svg>
    </button>
    <!-- div+role instead of ul/li: .vp-doc ul/.vp-doc li+li theme rules
         (list-style, padding, margin) would otherwise win on specificity. -->
    <div v-if="open" ref="list" class="gd-select-popup" role="listbox" @keydown="onListKeydown">
      <div
        v-for="o in options"
        :key="o.value"
        class="gd-select-option"
        role="option"
        :aria-selected="o.value === modelValue"
        tabindex="-1"
        @click="choose(o)"
      >
        {{ o.label }}
      </div>
    </div>
  </div>
</template>