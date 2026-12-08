<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { FAMILIES, mulberry32, dms } from './gen.js'
import GdSelect from './GdSelect.vue'

const familySel = ref('R')
const seedInput = ref('')
const task = ref(null)
const difficulty = ref({})

const familyOptions = [
  { value: 'R', label: 'Случайное семейство' },
  ...FAMILIES.map((f) => ({ value: f.id, label: f.title })),
]

const activeFam = computed(() => FAMILIES.find((f) => f.id === familySel.value) ?? null)

function defaultsFor(fam) {
  const d = {}
  if (fam) for (const k of fam.difficulty) d[k.id] = k.def
  return d
}

// flush: 'sync' — reset right after v-model assigns, before any other handler
watch(familySel, () => {
  difficulty.value = defaultsFor(activeFam.value)
}, { flush: 'sync' })

function buildOpts() {
  const fam = activeFam.value
  if (!fam) return null
  const opts = {}
  for (const k of fam.difficulty) {
    let v = difficulty.value[k.id]
    if (k.type === 'choice') {
      if (!k.options.some(([val]) => val === v)) v = k.def
    } else {
      if (v === '' || v === null) v = k.def
      v = Math.round(Number(v))
      if (!Number.isInteger(v)) v = k.def
      v = Math.min(k.max, Math.max(k.min, v))
    }
    opts[k.id] = v
    difficulty.value[k.id] = v
  }
  return opts
}

function randomSeed() {
  seedInput.value = String(Math.floor(Math.random() * 2 ** 32))
}

function generate() {
  let seed
  if (/^\d+$/.test(seedInput.value.trim())) {
    seed = parseInt(seedInput.value.trim(), 10)
  } else {
    seed = Math.floor(Math.random() * 2 ** 32)
  }
  const fam =
    familySel.value === 'R'
      ? FAMILIES[(((seed % FAMILIES.length) + FAMILIES.length) % FAMILIES.length)]
      : FAMILIES.find((f) => f.id === familySel.value)
  const rng = mulberry32(seed)
  const opts = buildOpts()
  const data = fam.generate(rng, opts ?? {})
  const answer = fam.solve(data)
  task.value = {
    family: fam.id,
    title: fam.title,
    timeEstimate: fam.timeEstimate,
    hints: fam.hints,
    seed,
    data,
    answer,
  }
  seedInput.value = String(seed)
  const params = new URLSearchParams()
  params.set('seed', seed)
  params.set('family', familySel.value)
  if (opts) for (const [id, v] of Object.entries(opts)) params.set(id, String(v))
  history.replaceState(null, '', `${location.pathname}?${params}`)
}

function fmtVal(cp) {
  const v = cp.value
  if (v === 0) return '0'
  if (cp.name.includes('°')) return dms(v, 1)
  return String(v)
}

onMounted(() => {
  const params = new URLSearchParams(location.search)
  const seedRaw = params.get('seed')
  const familyRaw = params.get('family')
  if (seedRaw && /^\d+$/.test(seedRaw)) {
    const seed = parseInt(seedRaw, 10)
    if (familyRaw === 'R' || FAMILIES.some((f) => f.id === familyRaw)) {
      familySel.value = familyRaw ?? 'R'
      seedInput.value = String(seed)
      const fam = activeFam.value
      if (fam) {
        for (const k of fam.difficulty) {
          const raw = params.get(k.id)
          if (raw === null) continue
          if (k.type === 'choice') {
            const v = Number(raw)
            if (k.options.some(([val]) => val === v)) difficulty.value[k.id] = v
          } else {
            const v = Math.round(Number(raw))
            if (Number.isInteger(v) && v >= k.min && v <= k.max) difficulty.value[k.id] = v
          }
        }
      }
      generate()
    }
  }
})
</script>

<template>
  <div class="gd-gen">
    <div class="gd-gen-controls">
      <div class="gd-gen-field">
        <span class="gd-gen-field-label" id="gd-family-label">Семейство</span>
        <GdSelect v-model="familySel" :options="familyOptions" labelled-by="gd-family-label" />
      </div>
      <label>
        Seed
        <span class="gd-gen-seed">
          <input
            v-model="seedInput"
            inputmode="numeric"
            placeholder="пусто — случайный"
          />
          <button
            class="gd-gen-wand"
            type="button"
            title="Случайный seed"
            aria-label="Случайный seed"
            @click="randomSeed"
          >
            <svg
              viewBox="0 0 24 24"
              width="15"
              height="15"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
              stroke-linecap="round"
              aria-hidden="true"
            >
              <path d="M4.5 19.5 14.5 9.5" />
              <path d="M17 3.5v4M15 5.5h4M6 3.5V6M4.75 4.75h2.5M19.5 14.5v3M18 16h3" />
            </svg>
          </button>
        </span>
      </label>
      <button class="gd-gen-btn" type="button" @click="generate">Сгенерировать задачу</button>
    </div>

    <div v-if="activeFam" class="gd-gen-difficulty">
      <p class="gd-gen-difficulty-title">Сложность — {{ activeFam.title }}</p>
      <div class="gd-gen-controls">
        <template v-for="k in activeFam.difficulty" :key="k.id">
          <div v-if="k.type === 'choice'" class="gd-gen-field">
            <span class="gd-gen-field-label" :id="`gd-diff-${k.id}`">{{ k.label }}</span>
            <GdSelect
              v-model="difficulty[k.id]"
              :options="k.options.map(([value, label]) => ({ value, label }))"
              :labelled-by="`gd-diff-${k.id}`"
            />
          </div>
          <label v-else>
            {{ k.label }}
            <input
              v-model.number="difficulty[k.id]"
              type="number"
              :min="k.min"
              :max="k.max"
              step="1"
            />
          </label>
        </template>
      </div>
    </div>
    <p v-else class="gd-gen-difficulty-note">
      Случайное семейство — сложность выбирается генератором автоматически. Выбери конкретное
      семейство, чтобы настроить её вручную.
    </p>

    <p v-if="!task" class="gd-gen-empty">
      Выбери семейство и нажми «Сгенерировать задачу». Одинаковый seed всегда даёт одну и ту же
      задачу — скопируй адрес страницы, чтобы поделиться условием.
    </p>

    <div v-else class="gd-gen-task">
      <p class="gd-gen-meta">
        <strong>{{ task.title }}</strong> · {{ task.timeEstimate }} · seed
        <code>{{ task.seed }}</code> · семейство {{ task.family }}
      </p>
      <p class="gd-gen-legend">{{ task.data.legend }}</p>
      <table>
        <thead>
          <tr>
            <th v-for="c in task.data.dataTable.cols" :key="c">{{ c }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, ri) in task.data.dataTable.rows" :key="ri">
            <td v-for="(cell, ci) in row" :key="ci">{{ cell }}</td>
          </tr>
        </tbody>
      </table>
      <p><strong>Что нужно сделать</strong></p>
      <ol>
        <li v-for="(s, i) in task.data.steps" :key="i">{{ s }}</li>
      </ol>
      <details v-for="(h, i) in task.hints" :key="i">
        <summary>💡 Подсказка {{ i + 1 }}</summary>
        <p>{{ h }}</p>
      </details>
      <details class="gd-gen-answer">
        <summary>Готовый ответ (эталон)</summary>
        <table>
          <thead>
            <tr>
              <th>Контрольная величина</th>
              <th>Значение</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(cp, i) in task.answer.checkpoints" :key="i">
              <td>{{ cp.name }}</td>
              <td>{{ fmtVal(cp) }}</td>
            </tr>
          </tbody>
        </table>
        <pre>{{ task.answer.answerMarkdown }}</pre>
        <p class="gd-gen-note">
          Эталонные значения пересчитаны независимо (tools/verify_gen.py): координаты и расстояния
          ≤ 0.01 м, углы ≤ 1″, объёмы ≤ 0.5 м³.
        </p>
      </details>
    </div>
  </div>
</template>