<script setup>
import { ref, onMounted } from 'vue'
import { FAMILIES, mulberry32, dms } from './gen.js'

const familySel = ref('R')
const seedInput = ref('')
const task = ref(null)

const familyOptions = [
  { id: 'R', title: 'Случайное семейство' },
  ...FAMILIES.map((f) => ({ id: f.id, title: f.title })),
]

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
  const data = fam.generate(rng)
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
  history.replaceState(null, '', `${location.pathname}?seed=${seed}&family=${familySel.value}`)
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
      generate()
    }
  }
})
</script>

<template>
  <div class="gd-gen">
    <div class="gd-gen-controls">
      <label>
        Семейство
        <select v-model="familySel">
          <option v-for="o in familyOptions" :key="o.id" :value="o.id">{{ o.title }}</option>
        </select>
      </label>
      <label>
        Seed
        <input v-model="seedInput" inputmode="numeric" placeholder="число, пусто — случайный" />
      </label>
      <button class="gd-gen-btn" type="button" @click="generate">Сгенерировать задачу</button>
    </div>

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