// Task generator for the "Генератор задач" page (SPEC.md 4.5.2, appendix A.6).
// Single source of truth: generate(rng, opts) builds the task, solve(data) recomputes
// the reference answer from the numeric copy of the visible data (meta), so the
// answer cannot drift apart from the data. Same seed (+ opts) → same task and answer.
// opts carries the difficulty knobs declared in each family's `difficulty` schema;
// a missing or invalid knob falls back to a random value within the family range.
// Conventions mirror tools/task1..5.py: azimuth from north (X), atan2(dY, dX),
// interior angles between rays (≤ 180°), clockwise-on-map traversal.

export function mulberry32(seed) {
  let a = seed >>> 0
  return function () {
    a |= 0
    a = (a + 0x6d2b79f5) | 0
    let t = Math.imul(a ^ (a >>> 15), 1 | a)
    t = Math.imul(t ^ (t >>> 7), t | 61)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

export function randRange(rng, min, max, step) {
  const steps = Math.round((max - min) / step)
  const v = min + step * Math.floor(rng() * (steps + 1))
  return round(v, 6)
}

export function randInt(rng, lo, hi) {
  return lo + Math.floor(rng() * (hi - lo + 1))
}

// Difficulty knob: the explicit opts value if it is an integer within [lo, hi],
// otherwise a random value — keeps generate(rng) backward compatible.
function pickInt(rng, opts, id, lo, hi) {
  const v = opts ? Math.round(Number(opts[id])) : NaN
  if (Number.isInteger(v) && v >= lo && v <= hi) return v
  return randInt(rng, lo, hi)
}

export function round(x, digits) {
  const f = 10 ** digits
  const r = Math.floor(Math.abs(x) * f + 0.5) / f
  return x < 0 ? -r : r
}

export function dms(deg, secDigits = 1) {
  const sign = deg < 0 ? '-' : ''
  const total = round(deg * 3600, secDigits)
  const a = Math.abs(total)
  const d = Math.floor(a / 3600)
  const rem = a - d * 3600
  const m = Math.floor(rem / 60)
  let s = round(rem - m * 60, secDigits)
  if (s >= 60) {
    m += 1
    s = round(s - 60, secDigits)
  }
  if (m >= 60) {
    d += 1
    m -= 60
  }
  return `${sign}${d}°${String(m).padStart(2, '0')}′${s.toFixed(secDigits)}″`
}

function roundMin(deg) {
  const m = deg * 60
  const r = Math.floor(Math.abs(m) + 0.5) * (m >= 0 ? 1 : -1)
  return r / 60
}

function round10sec(deg) {
  const s = deg * 3600
  const r = Math.floor(Math.abs(s) / 10 + 0.5) * 10 * (s >= 0 ? 1 : -1)
  return r / 3600
}

function sum(arr) {
  return arr.reduce((a, b) => a + b, 0)
}

function fmt(x, digits = 2) {
  const v = x === 0 ? 0 : x
  return v.toFixed(digits)
}

function fmtSigned(x, digits = 3) {
  const v = x === 0 ? 0 : x
  return (v >= 0 ? '+' : '') + v.toFixed(digits)
}

function fmtPicket(m) {
  return `0+${String(m).padStart(3, '0')}`
}

function azDeg(p, q) {
  const deg = (Math.atan2(q[1] - p[1], q[0] - p[0]) * 180) / Math.PI
  return ((deg % 360) + 360) % 360
}

function cr(o, p, q) {
  return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
}

function segProperInt(a, b, c, d) {
  const o1 = Math.sign(cr(a, b, c))
  const o2 = Math.sign(cr(a, b, d))
  const o3 = Math.sign(cr(c, d, a))
  const o4 = Math.sign(cr(c, d, b))
  return o1 !== o2 && o3 !== o4 && o1 !== 0 && o2 !== 0 && o3 !== 0 && o4 !== 0
}

function divmodFloor(a, b) {
  const q = Math.floor(a / b)
  return [q, a - q * b]
}

function splitInt(total, n, maxAbs, rng) {
  // Split total into n integer parts, each |part| ≤ maxAbs.
  // Bounds keep every remainder feasible; the last part takes the rest.
  const e = []
  let rem = total
  for (let i = 0; i < n - 1; i++) {
    const k = n - 1 - i
    const lo = Math.max(-maxAbs, rem - maxAbs * k)
    const hi = Math.min(maxAbs, rem + maxAbs * k)
    const v = randInt(rng, lo, hi)
    e.push(v)
    rem -= v
  }
  e.push(rem)
  return e
}

// ---------------------------------------------------------------------------
// G1 — mini closed traverse (SPEC A.6: n=3–5 sides, S=80–250 m step 0.1,
// fβ=20–60″, coordinates 1000–2000 m, fβдоп=±1′·√n, 1/Mдоп=1/2000).
// The polygon is built by walking with integer-minute true angles; the last
// side closes back to P0. Observed angles = true angles rounded to 1′ plus an
// injected fβ in whole seconds, so the fβ computed from the data is exact.
// ---------------------------------------------------------------------------

const G1 = {
  id: 'G1',
  title: 'Мини-ход (замкнутый теодолитный)',
  timeEstimate: '30–60 мин',
  hints: [
    'Угловая невязка: fβ = Σβизм − (n−2)·180°. Поправка vβ = −fβ/n — на каждый угол поровну; округляй до 0.1″.',
    'Азимуты рекуррентно: α(i+1) = α(i) + 180° − βур(i+1), нормировка в 0–360°. Начальный азимут дан в легенде.',
    '1/M = ΣS / fS, где fS = √(fX² + fY²). Знаменатель M больше допуска (2000) — ход записывается. Типовая ошибка: забыть нормировку азимута (mod 360).',
  ],
  difficulty: [
    { id: 'n', label: 'Число сторон', min: 3, max: 5, def: 4 },
  ],
  generate(rng, opts) {
    const n = pickInt(rng, opts, 'n', 3, 5)
    let accepted = null
    for (let attempt = 0; attempt < 4000; attempt++) {
      const p0 = [randInt(rng, 1000, 2000), randInt(rng, 1000, 2000)]
      const alpha0 = randInt(rng, 0, 359)
      const sFree = []
      for (let i = 0; i < n - 1; i++) sFree.push(randRange(rng, 80, 250, 0.1))
      const bFree = []
      for (let i = 0; i < n - 2; i++) bFree.push(randInt(rng, 40 * 60, 120 * 60))
      // Walk with the true angles (clockwise on map; same convention as task1.py).
      const pts = [p0]
      const alphas = [alpha0]
      for (let i = 0; i < n - 1; i++) {
        const rad = (alphas[i] * Math.PI) / 180
        pts.push([
          pts[i][0] + sFree[i] * Math.cos(rad),
          pts[i][1] + sFree[i] * Math.sin(rad),
        ])
        if (i < n - 2) {
          alphas.push((alphas[i] + 180 - bFree[i] / 60) % 360)
        }
      }
      const sLast = Math.hypot(pts[n - 1][0] - p0[0], pts[n - 1][1] - p0[1])
      if (sLast < 80 || sLast > 250) continue
      let inside = true
      for (const p of pts) {
        if (p[0] < 1000 || p[0] > 2000 || p[1] < 1000 || p[1] > 2000) inside = false
      }
      if (!inside) continue
      // True interior angles from geometry (angle between rays, ≤ 180°).
      const bt = []
      for (let i = 0; i < n; i++) {
        const prev = pts[(i - 1 + n) % n]
        const cur = pts[i]
        const next = pts[(i + 1) % n]
        const a1 = azDeg(cur, prev)
        const a2 = azDeg(cur, next)
        let d = Math.abs(a1 - a2) % 360
        if (d > 180) d = 360 - d
        bt.push(d)
      }
      if (bt.some((b) => b < 30 || b > 150)) continue
      // Reject self-intersecting polygons: every pair of non-adjacent sides
      // (generalizes the old n=4-only check; needed for n=5).
      let selfInt = false
      for (let i = 0; i < n && !selfInt; i++) {
        for (let j = i + 2; j < n; j++) {
          if (i === 0 && j === n - 1) continue
          if (segProperInt(pts[i], pts[(i + 1) % n], pts[j], pts[(j + 1) % n])) {
            selfInt = true
            break
          }
        }
      }
      if (selfInt) continue
      // Observed angles: true values rounded to 1′, then an exact fβ injection.
      const betaBase = bt.map(roundMin)
      const residualSec = Math.round((sum(betaBase) - (n - 2) * 180) * 3600)
      const fbTarget = randInt(rng, 20, 60)
      const sumE = fbTarget - residualSec
      if (Math.abs(sumE) > 30 * n) continue
      const eps = splitInt(sumE, n, 30, rng)
      const betaObs = betaBase.map((b, i) => b + eps[i] / 3600)
      const fbCheck = Math.round((sum(betaObs) - (n - 2) * 180) * 3600)
      if (fbCheck !== fbTarget) throw new Error('G1: fβ injection failed')
      accepted = { p0, alpha0, betaObs, sidesObs: [...sFree, round(sLast, 1)] }
      break
    }
    if (!accepted) throw new Error('G1: no valid polygon in 4000 attempts')
    const { p0, alpha0, betaObs, sidesObs } = accepted
    return {
      legend:
        `Замкнутый теодолитный ход: n = ${n} ${n === 5 ? 'сторон' : 'стороны'}, ` +
        `исходная точка P0 (${p0[0]}; ${p0[1]}), ` +
        `начальный дирекционный угол α(P0P1) = ${alpha0}°. ` +
        `Стороны округлены до 0.1 м, углы — до 1′ (плюс систематическая невязка). ` +
        `Допуски (допущения задачи): fβдоп = ±1′·√n; 1/Mдоп = 1/2000 — ` +
        `если в методичке кафедры (moodle.nnst.ru) другие значения, берите методичку.`,
      dataTable: {
        cols: ['Вершина', 'Внутренний угол βизм', 'Сторона', 'Длина Sизм, м'],
        rows: Array.from({ length: n }, (_, i) => [
          `P${i}`,
          dms(betaObs[i], 0),
          `P${i}P${(i + 1) % n}`,
          fmt(sidesObs[i], 1),
        ]),
      },
      steps: [
        '[Excel] Журнал хода: Σβизм; невязка fβ = Σβизм − (n−2)·180°, допуск ±1′·√n.',
        '[Excel] Поправка vβ = −fβ/n на каждый угол; уравненные углы βур = βизм + vβ.',
        '[Excel] Азимуты: α(i+1) = α(i) + 180° − βур(i+1) (mod 360), начальный азимут — из легенды.',
        '[Excel] Приращения ΔX = S·cos α, ΔY = S·sin α; невязки fX = ΣΔX, fY = ΣΔY; fS = √(fX² + fY²).',
        '[Excel] Относительная точность 1/M = ΣS / fS — сравнить знаменатель M с допуском 2000.',
        '[Excel] Распределение невязок (Bowditch, пропорционально сторонам); уравненные координаты вершин.',
        '[AutoCAD] План хода 1:1000: вершины, стороны, подписи углов и длин.',
      ],
      meta: { n, p0, alpha0, betaObsDeg: betaObs, sidesObs },
    }
  },
  solve(data) {
    const m = data.meta
    const n = m.n
    const sumB = sum(m.betaObsDeg)
    const fbRaw = (sumB - (n - 2) * 180) * 3600
    const fb = round(fbRaw, 1)
    const vBeta = round(-fb / n, 1)
    const betaCorr = m.betaObsDeg.map((b) => b + vBeta / 3600)
    const alphaW = [m.alpha0]
    for (let i = 1; i < n; i++) alphaW.push((alphaW[i - 1] + 180 - betaCorr[i]) % 360)
    const dx = m.sidesObs.map((s, i) => s * Math.cos((alphaW[i] * Math.PI) / 180))
    const dy = m.sidesObs.map((s, i) => s * Math.sin((alphaW[i] * Math.PI) / 180))
    const fX = sum(dx)
    const fY = sum(dy)
    const fS = Math.hypot(fX, fY)
    const sumS = sum(m.sidesObs)
    const M = Math.round(sumS / fS)
    // Bowditch distribution, proportional to side lengths (as in task1.py).
    const vxs = m.sidesObs.map((s) => (-fX * s) / sumS)
    const vys = m.sidesObs.map((s) => (-fY * s) / sumS)
    const adj = [[m.p0[0], m.p0[1]]]
    let cx = m.p0[0]
    let cy = m.p0[1]
    for (let i = 0; i < n; i++) {
      cx += dx[i] + vxs[i]
      cy += dy[i] + vys[i]
      adj.push([round(cx, 2), round(cy, 2)])
    }
    const passes = M >= 2000
    const checkpoints = [
      { name: 'fβ, ″', value: fb },
      { name: 'vβ, ″', value: vBeta },
      { name: 'fX, м', value: round(fX, 2) },
      { name: 'fY, м', value: round(fY, 2) },
      { name: 'fS, м', value: round(fS, 2) },
      { name: 'M (знаменатель 1/M)', value: M },
    ]
    const lines = [
      'Проверка хода (эталон):',
      '',
      '| Величина | Значение |',
      '|----------|----------|',
      `| Σβизм | ${dms(sumB, 1)} |`,
      `| fβ | ${fmtSigned(fb, 1)}″ |`,
      `| fβдоп = ±1′·√${n} | ±${fmt(60 * Math.sqrt(n), 1)}″ |`,
      `| vβ на угол | ${fmtSigned(vBeta, 1)}″ |`,
      `| fX | ${fmtSigned(fX, 2)} м |`,
      `| fY | ${fmtSigned(fY, 2)} м |`,
      `| fS | ${fmt(fS, 2)} м |`,
      `| 1/M | 1/${M} (допуск 1/2000 — ${passes ? 'проходит' : 'не проходит'}) |`,
      '',
      'Уравненные координаты (Bowditch):',
      '',
      '| Вершина | X ур., м | Y ур., м |',
      '|-------|----------|----------|',
    ]
    for (let i = 0; i < n; i++) {
      lines.push(`| P${i} | ${fmt(adj[i][0], 2)} | ${fmt(adj[i][1], 2)} |`)
    }
    return { checkpoints, answerMarkdown: lines.join('\n') }
  },
}

// ---------------------------------------------------------------------------
// G2 — mini tacheometry (SPEC A.6: 5–10 points, l=0.30–2.50 m step 0.01,
// α=−10°…+12° step 1′, station (500;500), Hст=100.00, i=1.50, v=2.00, K=100).
// ---------------------------------------------------------------------------

const G2 = {
  id: 'G2',
  title: 'Мини-тахеометрия',
  timeEstimate: '30–60 мин',
  hints: [
    'K = 100 — тагометрический коэффициент; D = K·l·cos²α — горизонтальное проложение. Типовая ошибка: считать K·l без cos²α.',
    'Знак вертикального угла α: при α < 0 точка ниже линии визирования; проверяй знак tan α при счёте h = D·tan α + i − v.',
    'После счёта X, Y — проверка правдоподобности: диапазон отметок H и знаки приращений должны соответствовать квадранту азимута.',
  ],
  difficulty: [
    { id: 'n', label: 'Число точек', min: 5, max: 10, def: 6 },
  ],
  generate(rng, opts) {
    const n = pickInt(rng, opts, 'n', 5, 10)
    const kinds = ['граница участка', 'угол здания', 'дерево', 'кол']
    const obs = []
    for (let i = 0; i < n; i++) {
      obs.push({
        name: `P${i + 1}`,
        kind: kinds[randInt(rng, 0, kinds.length - 1)],
        l: randRange(rng, 0.3, 2.5, 0.01),
        aDeg: randInt(rng, -600, 720) / 60,
        azDeg: randInt(rng, 0, 359),
      })
    }
    return {
      legend:
        'Тахеометрический обход: станция S (500.00; 500.00), Hст = 100.00 м, ' +
        'i = 1.50 м, v = 2.00 м, K = 100. Формулы: D = K·l·cos²α; h = D·tan α + i − v; ' +
        'H = Hст + h; X = Xст + D·cos α_аз; Y = Yст + D·sin α_аз.',
      dataTable: {
        cols: ['Точка', 'Вид', 'l, м', 'α верт.', 'α азимут'],
        rows: obs.map((o) => [o.name, o.kind, fmt(o.l, 2), dms(o.aDeg, 0), `${o.azDeg}°`]),
      },
      steps: [
        '[Excel] Журнал наблюдений: l, α верт., азимут — перенеси из таблицы.',
        '[Excel] Горизонтальные проложения D = K·l·cos²α (K = 100).',
        '[Excel] Превышения h = D·tan α + i − v и отметки H = Hст + h.',
        '[Excel] Координаты X = Xст + D·cos α_аз, Y = Yст + D·sin α_аз.',
        '[Excel] Проверка правдоподобности: диапазон отметок, выбросы, знаки приращений.',
        '[AutoCAD] План 1:2000: символы точек с подписями отметок (текст или атрибуты).',
        '[Civil 3D] Бонус: поверхность из каталога точек + изолинии с шагом 2 м.',
      ],
      meta: { station: [500, 500], hSt: 100.0, iHi: 1.5, vHi: 2.0, K: 100, obs },
    }
  },
  solve(data) {
    const m = data.meta
    const out = []
    const heights = []
    for (const o of m.obs) {
      const aRad = (o.aDeg * Math.PI) / 180
      const d = m.K * o.l * Math.cos(aRad) ** 2
      const h = d * Math.tan(aRad) + m.iHi - m.vHi
      const hAbs = m.hSt + h
      const azRad = (o.azDeg * Math.PI) / 180
      const x = m.station[0] + d * Math.cos(azRad)
      const y = m.station[1] + d * Math.sin(azRad)
      out.push({ ...o, d, h, hAbs, x, y })
      heights.push(hAbs)
    }
    const sumH = sum(heights)
    const minH = Math.min(...heights)
    const maxH = Math.max(...heights)
    const checkpoints = []
    for (const r of out) {
      checkpoints.push(
        { name: `D ${r.name}, м`, value: round(r.d, 2) },
        { name: `h ${r.name}, м`, value: round(r.h, 2) },
        { name: `H ${r.name}, м`, value: round(r.hAbs, 2) },
        { name: `X ${r.name}, м`, value: round(r.x, 2) },
        { name: `Y ${r.name}, м`, value: round(r.y, 2) },
      )
    }
    checkpoints.push(
      { name: 'ΣH, м', value: round(sumH, 2) },
      { name: 'min H, м', value: round(minH, 2) },
      { name: 'max H, м', value: round(maxH, 2) },
    )
    const lines = [
      'Каталог тахеометрического хода (эталон):',
      '',
      '| Точка | l, м | α верт. | D, м | h, м | H, м | X, м | Y, м |',
      '|-------|------|---------|------|------|------|------|------|',
    ]
    for (const r of out) {
      lines.push(
        `| ${r.name} | ${fmt(r.l, 2)} | ${dms(r.aDeg, 0)} | ${fmt(r.d, 2)} | ${fmtSigned(r.h, 2)} | ${fmt(r.hAbs, 2)} | ${fmt(r.x, 2)} | ${fmt(r.y, 2)} |`,
      )
    }
    lines.push('', `Диапазон отметок: ${fmt(minH, 2)}…${fmt(maxH, 2)} м`)
    lines.push(`ΣH / среднее H: ${fmt(sumH, 2)} м / ${fmt(sumH / out.length, 2)} м`)
    return { checkpoints, answerMarkdown: lines.join('\n') }
  },
}

// ---------------------------------------------------------------------------
// G3 — mini leveling (SPEC A.6: 4–8 sections, step 20–50 m, BM=98.00–102.00
// step 0.001, fh=5–25 mm, tolerance ±40√n mm). True height differences are
// integers in mm; observed = true + injected fh split into whole-mm errors.
// ---------------------------------------------------------------------------

const G3 = {
  id: 'G3',
  title: 'Мини-нивелирный ход',
  timeEstimate: '30–60 мин',
  hints: [
    'Невязка хода: fh = Σhизм − (Hкон − Hнач). Сравни |fh| с допуском ±40√n мм (n — число секций).',
    'Поправки распределяются поровну целыми миллиметрами (метод наибольших остатков): Σv = −fh должно выйти ровно.',
    'Уравненные отметки — накопительная сумма уравненных превышений от BM. Контроль: отметка последней станции = Hкон.',
  ],
  difficulty: [
    { id: 'n', label: 'Число секций', min: 4, max: 8, def: 5 },
  ],
  generate(rng, opts) {
    const n = pickInt(rng, opts, 'n', 4, 8)
    const step = randInt(rng, 20, 50)
    const hBmMm = randInt(rng, 98000, 102000)
    const hTrue = []
    for (let i = 0; i < n; i++) hTrue.push(randInt(rng, -500, 800))
    const hEndMm = hBmMm + sum(hTrue)
    const fh = randInt(rng, 5, 25) * (rng() < 0.5 ? -1 : 1)
    const e = splitInt(fh, n, 10, rng)
    const hObsMm = hTrue.map((h, i) => h + e[i])
    return {
      legend:
        `Нивелирный ход: BM H = ${(hBmMm / 1000).toFixed(3)} м; ` +
        `станций ${n}, шаг ${step} м (пикетаж 0+000 … ${fmtPicket((n - 1) * step)}). ` +
        `Hкон = ${(hEndMm / 1000).toFixed(3)} м (допущение задачи: отметка второй опоры известна). ` +
        `Превышения округлены до 1 мм; внесена невязка fh. ` +
        `Допуск (допущение задачи): fhдоп = ±40√n мм — если в методичке кафедры ` +
        `(moodle.nnst.ru) другие значения, берите методичку.`,
      dataTable: {
        cols: ['Секция', 'Пикет', 'hизм, м'],
        rows: Array.from({ length: n }, (_, i) => [
          String(i + 1),
          fmtPicket(i * step),
          fmtSigned(hObsMm[i] / 1000, 3),
        ]),
      },
      steps: [
        '[Excel] Журнал хода: Σhизм; невязка fh = Σhизм − (Hкон − Hнач).',
        '[Excel] Сравнение |fh| с допуском ±40√n мм (допущение задачи).',
        '[Excel] Распределение невязки: поправки целыми мм, метод наибольших остатков, Σv = −fh ровно.',
        '[Excel] Уравненные превышения hур = hизм + v; уравненные отметки — накопительная сумма от BM (контроль: последняя = Hкон).',
        '[AutoCAD] Профиль 1:1000 (гориз.) / 1:100 (верт.): земная поверхность, пикетаж, подписи отметок.',
        '[Civil 3D] Альтернатива: профиль по поверхности из тех же отметок.',
      ],
      meta: { n, step, hBmMm, hObsMm, hEndMm },
    }
  },
  solve(data) {
    const m = data.meta
    const n = m.n
    const sumMm = sum(m.hObsMm)
    const fhMm = sumMm - (m.hEndMm - m.hBmMm)
    const tolMm = round(40 * Math.sqrt(n), 1)
    const [q, rem] = divmodFloor(-fhMm, n)
    const vMm = Array.from({ length: n }, (_, i) => q + (i < rem ? 1 : 0))
    const hAdjMm = m.hObsMm.map((h, i) => h + vMm[i])
    const heightsMm = [m.hBmMm]
    for (let i = 0; i < n; i++) heightsMm.push(heightsMm[i] + hAdjMm[i])
    if (heightsMm[n] !== m.hEndMm) throw new Error('G3: leveling closure failed')
    const checkpoints = [
      { name: 'Σhизм, м', value: round(sumMm / 1000, 3) },
      { name: 'fh, мм', value: fhMm },
      { name: 'fhдоп, мм', value: tolMm },
      { name: 'Σhур, м', value: round((m.hEndMm - m.hBmMm) / 1000, 3) },
    ]
    for (let i = 0; i < n; i++) {
      checkpoints.push({
        name: `отметка ${fmtPicket(i * m.step)}, м`,
        value: round(heightsMm[i + 1] / 1000, 3),
      })
    }
    const lines = [
      'Проверка хода (эталон):',
      '',
      '| Величина | Значение |',
      '|----------|----------|',
      `| Σhизм | ${fmtSigned(sumMm / 1000, 3)} м |`,
      `| fh | ${fmtSigned(fhMm, 0)} мм |`,
      `| fhдоп = ±40√${n} | ±${fmt(tolMm, 1)} мм |`,
      `| Поправки v_i, мм | ${vMm.join(', ')} |`,
      `| Σhур | ${fmtSigned((m.hEndMm - m.hBmMm) / 1000, 3)} м |`,
      '',
      'Уравненные отметки (эталон):',
      '',
      '| Пикет | hизм, м | v, мм | hур, м | Отметка, м |',
      '|-------|---------|------|--------|------------|',
      `| BM | — | — | — | ${fmt(m.hBmMm / 1000, 3)} |`,
    ]
    for (let i = 0; i < n; i++) {
      lines.push(
        `| ${fmtPicket(i * m.step)} | ${fmtSigned(m.hObsMm[i] / 1000, 3)} | ${fmtSigned(vMm[i], 0)} | ${fmtSigned(hAdjMm[i] / 1000, 3)} | ${fmt(heightsMm[i + 1] / 1000, 3)} |`,
      )
    }
    return { checkpoints, answerMarkdown: lines.join('\n') }
  },
}

// ---------------------------------------------------------------------------
// G4 — mini setting-out (SPEC A.6: 3–5 points, r=20–150 m, 1–2 bases,
// angles to 10″, distances to 0.01 m). Course convention (task4.py): the
// reference azimuth α(AB) is used from BOTH bases; reverse check ≤ 0.01 m.
// ---------------------------------------------------------------------------

const G4 = {
  id: 'G4',
  title: 'Мини-разбивка (полярный способ)',
  timeEstimate: '30–60 мин',
  hints: [
    'Расстояние: r = √(ΔX² + ΔY²), где ΔX = Xпр − Xбаз, ΔY = Yпр − Yбаз. Округляй до 0.01 м.',
    'Угол β = α_опор − α(базис→точка), нормировка в 0–360°: =ОСТАТ(…;360). Азимут из координат: =ОСТАТ(ГРАДУСЫ(ATAN2(ΔX;ΔY));360) — у ATAN2 сначала ΔX (север).',
    'Зачем обратная проверка: по r и β восстанавливают координаты точки и сравнивают с проектными — она ловит грубые ошибки каталога до выноса в натуру (невязка ≤ 0.01 м).',
  ],
  difficulty: [
    { id: 'n', label: 'Число точек', min: 3, max: 5, def: 4 },
    { id: 'nBase', label: 'Число базисных точек', min: 1, max: 2, def: 1 },
  ],
  generate(rng, opts) {
    const n = pickInt(rng, opts, 'n', 3, 5)
    const nBase = pickInt(rng, opts, 'nBase', 1, 2)
    const ax = randRange(rng, 1000, 1100, 0.01)
    const ay = randRange(rng, 1000, 1100, 0.01)
    const A = [ax, ay]
    let B = null
    let alphaRefDeg = 0
    if (nBase === 2) {
      for (let attempt = 0; attempt < 200; attempt++) {
        const bx = randRange(rng, 1000, 1100, 0.01)
        const by = randRange(rng, 1100, 1200, 0.01)
        const ab = Math.hypot(bx - ax, by - ay)
        if (ab >= 30 && ab <= 200) {
          B = [bx, by]
          break
        }
      }
      if (!B) throw new Error('G4: no valid base pair in 200 attempts')
      alphaRefDeg = round10sec(azDeg(A, B))
    } else {
      alphaRefDeg = randInt(rng, 0, 359)
    }
    const points = []
    for (let i = 0; i < n; i++) {
      const r = randRange(rng, 20, 150, 0.01)
      const az = randInt(rng, 0, 359)
      const rad = (az * Math.PI) / 180
      points.push({
        name: `Т${i + 1}`,
        x: round(ax + r * Math.cos(rad), 2),
        y: round(ay + r * Math.sin(rad), 2),
      })
    }
    const bases =
      nBase === 2
        ? [
            { name: 'A', x: ax, y: ay },
            { name: 'B', x: B[0], y: B[1] },
          ]
        : [{ name: 'A', x: ax, y: ay }]
    const legend =
      nBase === 2
        ? `Разбивочный каталог (полярный способ): базисные точки A (${fmt(ax, 2)}; ${fmt(ay, 2)}), ` +
          `B (${fmt(B[0], 2)}; ${fmt(B[1], 2)}). AB = ${fmt(Math.hypot(B[0] - ax, B[1] - ay), 2)} м, ` +
          `α(AB) = ${dms(alphaRefDeg, 0)}. Точки — в таблице. ` +
          `Допуск обратной проверки: ≤ 0.01 м (допущение задачи).`
        : `Разбивочный каталог (полярный способ): базисная точка A (${fmt(ax, 2)}; ${fmt(ay, 2)}). ` +
          `Начальный азимут α₀ = ${alphaRefDeg}° (задан). Точки — в таблице. ` +
          `Допуск обратной проверки: ≤ 0.01 м (допущение задачи).`
    return {
      legend,
      dataTable: {
        cols: ['Точка', 'Xпр, м', 'Yпр, м'],
        rows: points.map((p) => [p.name, fmt(p.x, 2), fmt(p.y, 2)]),
      },
      steps: [
        '[Excel] Каталог: r = √(ΔX² + ΔY²) от каждой базисной точки, округление до 0.01 м.',
        '[Excel] Углы β = α_опор − α(базис→точка) с нормировкой: =ОСТАТ(…;360); азимут из координат =ОСТАТ(ГРАДУСЫ(ATAN2(ΔX;ΔY));360) — у ATAN2 сначала ΔX (север).',
        '[Excel] Обратная проверка: по r и β восстановить координаты, сравнить с проектными (невязка ≤ 0.01 м).',
        '[AutoCAD] Нанести разбивочные точки и оси на план (символы с подписями координат).',
        '[Civil 3D] Нанести точки на план; сравнить нанесённые элементы с проектными (≤ 2 мм на бумаге при печати 1:500).',
      ],
      meta: { bases, points, alphaRefDeg },
    }
  },
  solve(data) {
    const m = data.meta
    const checkpoints = []
    let worst = 0
    const lines = [
      'Разбивочный каталог (эталон):',
      '',
      '| База | Точка | r, м | β |',
      '|------|-------|------|---|',
    ]
    for (const base of m.bases) {
      for (const p of m.points) {
        const dx = p.x - base.x
        const dy = p.y - base.y
        const r = round(Math.hypot(dx, dy), 2)
        const az = azDeg([base.x, base.y], [p.x, p.y])
        const beta = round10sec((m.alphaRefDeg - az) % 360)
        const azRec = (m.alphaRefDeg - beta) % 360
        const rad = (azRec * Math.PI) / 180
        const rx = base.x + r * Math.cos(rad)
        const ry = base.y + r * Math.sin(rad)
        const miss = Math.hypot(rx - p.x, ry - p.y)
        worst = Math.max(worst, miss)
        checkpoints.push(
          { name: `r ${base.name} ${p.name}, м`, value: r },
          { name: `β ${base.name} ${p.name}, °`, value: beta },
        )
        lines.push(`| ${base.name} | ${p.name} | ${fmt(r, 2)} | ${dms(beta, 1)} |`)
      }
    }
    checkpoints.push({ name: 'max обратная проверка, м', value: round(worst, 3) })
    lines.push('', `Максимальная невязка обратной проверки: ${fmt(round(worst, 3), 3)} м (допуск ≤ 0.01 м).`)
    return { checkpoints, answerMarkdown: lines.join('\n') }
  },
}

// ---------------------------------------------------------------------------
// G5 — mini volumes (SPEC A.6: either 3–6 cross-sections, areas 50–500 m²
// (trapezoidal formula), or a 3×3 grid, step 20 m, heights 103–107 m, Hпр
// strictly between min and max; volumes by mean-height method).
// ---------------------------------------------------------------------------

const G5 = {
  id: 'G5',
  title: 'Мини-объёмы работ',
  timeEstimate: '30–60 мин',
  hints: [
    'Формула трапеций между соседними поперечниками: V = L·(S₁ + S₂)/2 — каждая соседняя пара даёт отдельный объём; итог = сумма.',
    'Знаки: Hср > Hпр — срез, Hср < Hпр — насыпь. Hср — среднее арифметическое отметок 4 углов квадрата.',
    'Метод средних отметок упрощён для смешанных квадратов (срез и насыпь в одном квадрате): точное значение даёт разбивка на треугольники или TIN-поверхность в Civil 3D. Сравни итог с отчётом объёмов (Analyze → Volumes Dashboard).',
  ],
  difficulty: [
    {
      id: 'variant',
      label: 'Вариант подзадачи',
      type: 'choice',
      options: [
        [0, 'Случайный'],
        [1, 'Поперечники (формула трапеций)'],
        [2, 'Сетка 3×3 (метод средних отметок)'],
      ],
      def: 0,
    },
    { id: 'k', label: 'Число поперечников', min: 3, max: 6, def: 4 },
  ],
  generate(rng, opts) {
    const variant =
      opts && (opts.variant === 1 || opts.variant === 2) ? opts.variant : randInt(rng, 1, 2)
    if (variant === 1) {
      const k = pickInt(rng, opts, 'k', 3, 6)
      const L = 20
      const areas = []
      for (let i = 0; i < k; i++) areas.push(randInt(rng, 50, 500))
      return {
        legend:
          `Поперечники: ${k} шт., шаг между поперечниками L = ${L} м (допущение задачи). ` +
          `Площади поперечников 50–500 м². Объёмы между соседними поперечниками — по формуле трапеций: ` +
          `V = L·(S_i + S_{i+1})/2.`,
        dataTable: {
          cols: ['Поперечник', 'Площадь S, м²'],
          rows: areas.map((s, i) => [String(i + 1), String(s)]),
        },
        steps: [
          '[Excel] Объём между соседними поперечниками: V_i = L·(S_i + S_{i+1})/2 (формула трапеций).',
          '[Excel] Итоговый объём: V = Σ V_i.',
          '[Civil 3D] Сверка: объёмы по поверхности (Volumes Dashboard) — порядок величины и знаки.',
        ],
        meta: { kind: 'sections', k, L, areas },
      }
    }
    let h = null
    let hPr = 0
    for (let attempt = 0; attempt < 50; attempt++) {
      const grid = []
      for (let r = 0; r < 3; r++) {
        const row = []
        for (let c = 0; c < 3; c++) row.push(randRange(rng, 103, 107, 0.01))
        grid.push(row)
      }
      const flat = grid.flat()
      const hMin = Math.min(...flat)
      const hMax = Math.max(...flat)
      if (hMax - hMin < 0.02) continue
      let pr = round(hMin + (hMax - hMin) * rng(), 2)
      if (pr <= hMin) pr = round(hMin + 0.01, 2)
      if (pr >= hMax) pr = round(hMax - 0.01, 2)
      h = grid
      hPr = pr
      break
    }
    if (!h) throw new Error('G5: no valid grid in 50 attempts')
    return {
      legend:
        `Сетка 3 × 3 узла (шаг 20 × 20 м), X₀ = Y₀ = 1000. ` +
        `Проектная отметка Hпр = ${fmt(hPr, 2)} м — между минимальной и максимальной отметками узлов. ` +
        `4 квадрата по 400 м². Объём каждого квадрата по методу средних отметок: ` +
        `V = (Hср − Hпр)·S (для смешанных квадратов — упрощение, см. подсказку 3).`,
      dataTable: {
        cols: ['X \\ Y', 'Y=1000', 'Y=1020', 'Y=1040'],
        rows: h.map((row, r) => [`X=${1000 + r * 20}`, ...row.map((v) => fmt(v, 2))]),
      },
      steps: [
        '[Excel] Hср по каждому из 4 квадратов — среднее арифметическое отметок 4 углов.',
        '[Excel] Знак работы: Hср > Hпр — срез, Hср < Hпр — насыпь.',
        '[Excel] Объём квадрата: V = (Hср − Hпр)·S, S = 400 м².',
        '[Excel] Итоги: Vcut, Vfill, баланс (Vcut − Vfill).',
        '[Civil 3D] Поверхность из 9 узлов + отчёт объёмов; сравни с ручным расчётом и объясни расхождение (TIN-интерполяция, смешанные квадраты).',
      ],
      meta: { kind: 'grid', h, hPr },
    }
  },
  solve(data) {
    const m = data.meta
    if (m.kind === 'sections') {
      const checkpoints = []
      const lines = [
        'Объёмы по формуле трапеций (эталон):',
        '',
        '| Участок | V, м³ |',
        '|---------|-------|',
      ]
      let total = 0
      for (let i = 0; i < m.k - 1; i++) {
        const v = (m.L * (m.areas[i] + m.areas[i + 1])) / 2
        total += v
        checkpoints.push({ name: `V ${i + 1}–${i + 2}, м³`, value: round(v, 1) })
        lines.push(`| ${i + 1}–${i + 2} | ${fmt(v, 1)} |`)
      }
      checkpoints.push({ name: 'V всего, м³', value: round(total, 1) })
      lines.push(`| **Итого** | **${fmt(total, 1)}** |`)
      return { checkpoints, answerMarkdown: lines.join('\n') }
    }
    const cellNames = ['К11', 'К12', 'К21', 'К22']
    const checkpoints = []
    const lines = [
      'Метод средних отметок (эталон):',
      '',
      '| Квадрат | Hср, м | Hср − Hпр, м | V, м³ | Срез/насыпь |',
      '|---------|--------|--------------|-------|-------------|',
    ]
    let vCut = 0
    let vFill = 0
    let ci = 0
    for (let i = 0; i < 2; i++) {
      for (let j = 0; j < 2; j++) {
        const quad = [m.h[i][j], m.h[i][j + 1], m.h[i + 1][j + 1], m.h[i + 1][j]]
        const hsr = sum(quad) / 4
        const d = hsr - m.hPr
        const v = d * 400
        const kind = v > 0 ? 'срез' : v < 0 ? 'насыпь' : '—'
        if (v > 0) vCut += v
        else if (v < 0) vFill += -v
        checkpoints.push({ name: `Hср ${cellNames[ci]}, м`, value: round(hsr, 3) })
        lines.push(`| ${cellNames[ci]} | ${fmt(hsr, 3)} | ${fmtSigned(d, 3)} | ${fmtSigned(v, 1)} | ${kind} |`)
        ci++
      }
    }
    const balance = vCut - vFill
    checkpoints.push(
      { name: 'Vcut, м³', value: round(vCut, 1) },
      { name: 'Vfill, м³', value: round(vFill, 1) },
      { name: 'Баланс, м³', value: round(balance, 1) },
    )
    lines.push(`| **Итого** | — | — | **Vcut = ${fmt(vCut, 1)}, Vfill = ${fmt(vFill, 1)}** | — |`)
    lines.push('', `Баланс (Vcut − Vfill): ${fmtSigned(balance, 1)} м³`)
    return { checkpoints, answerMarkdown: lines.join('\n') }
  },
}

export const FAMILIES = [G1, G2, G3, G4, G5]
