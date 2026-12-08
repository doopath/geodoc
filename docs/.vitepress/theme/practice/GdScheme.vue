<script setup>
import { computed } from 'vue'

// Practice-task scheme (SPEC 4.5.1, block 7): renders survey point/line data
// as an SVG chart instead of ASCII art. Pure computed geometry — SSR-safe.
const props = defineProps({
  // [{ x, y, label? }] — plan points (x east-ish axis, y up) or profile stations
  points: { type: Array, required: true },
  // [[pointIndex, ...], ...] — polylines; last index may repeat the first to close
  lines: { type: Array, default: () => [] },
  // flat segment labels across all lines, in order
  edgeLabels: { type: Array, default: () => [] },
  xLabel: { type: String, default: '' },
  yLabel: { type: String, default: '' },
  // true for plans: expand the short axis so 1 unit of x == 1 unit of y on screen
  equalAspect: { type: Boolean, default: false },
})

const W = 640
const H = 400
const ML = 58
const MR = 18
const MT = 16
const MB = 48
const PW = W - ML - MR
const PH = H - MT - MB

function fmt(v) {
  const r = Math.round(v * 1e6) / 1e6
  return String(r === 0 ? 0 : r)
}

// 1/2/5 * 10^k step closest to span/6 ticks
function niceStep(span) {
  const raw = span / 6
  const mag = 10 ** Math.floor(Math.log10(raw))
  const n = raw / mag
  return (n <= 1 ? 1 : n <= 2 ? 2 : n <= 5 ? 5 : 10) * mag
}

function ticksIn(min, max) {
  const step = niceStep(max - min)
  const out = []
  for (let v = Math.ceil(min / step) * step; v <= max + step * 1e-9; v += step) {
    out.push(Math.round(v * 1e6) / 1e6)
  }
  return out
}

const model = computed(() => {
  const pts = props.points
  const xs = pts.map((p) => p.x)
  const ys = pts.map((p) => p.y)
  let x0 = Math.min(...xs)
  let x1 = Math.max(...xs)
  let y0 = Math.min(...ys)
  let y1 = Math.max(...ys)
  if (x1 - x0 < 1e-9) {
    x0 -= 1
    x1 += 1
  }
  if (y1 - y0 < 1e-9) {
    y0 -= 1
    y1 += 1
  }
  const spanX = x1 - x0
  const spanY = y1 - y0
  x0 -= spanX * 0.06
  x1 += spanX * 0.06
  y0 -= spanY * 0.06
  y1 += spanY * 0.06

  let s = Math.min(PW / (x1 - x0), PH / (y1 - y0))
  if (props.equalAspect) {
    const cx = (x0 + x1) / 2
    const cy = (y0 + y1) / 2
    const hx = PW / 2 / s
    const hy = PH / 2 / s
    x0 = cx - hx
    x1 = cx + hx
    y0 = cy - hy
    y1 = cy + hy
  }
  const sx = (x) => ML + (x - x0) * s
  const sy = (y) => MT + PH - (y - y0) * s

  const placed = pts.map((p) => {
    const cx = sx(p.x)
    const cy = sy(p.y)
    const label = p.label ?? ''
    // flip the label to the left near the right edge, below near the top edge
    const w = label.length * 6.8
    let anchor = 'start'
    let lx = cx + 7
    if (lx + w > W - MR + 4) {
      anchor = 'end'
      lx = cx - 7
    }
    let ly = cy - 7
    if (ly - 11 < MT) ly = cy + 16
    return { cx, cy, label, lx, ly, anchor }
  })

  const polylines = props.lines.map((line) =>
    line.map((i) => `${sx(pts[i].x)},${sy(pts[i].y)}`).join(' '),
  )

  const edges = []
  let ei = 0
  for (const line of props.lines) {
    for (let k = 0; k + 1 < line.length; k++) {
      const text = props.edgeLabels[ei] ?? ''
      if (text) {
        const a = pts[line[k]]
        const b = pts[line[k + 1]]
        edges.push({
          x: (sx(a.x) + sx(b.x)) / 2,
          y: (sy(a.y) + sy(b.y)) / 2 - 5,
          text,
        })
      }
      ei++
    }
  }

  return {
    sx,
    sy,
    xt: ticksIn(x0, x1),
    yt: ticksIn(y0, y1),
    placed,
    polylines,
    edges,
  }
})

const aria = computed(() =>
  [props.xLabel, props.yLabel, ...props.points.map((p) => p.label).filter(Boolean)]
    .filter(Boolean)
    .join('; '),
)
</script>

<template>
  <div class="gd-scheme">
    <svg :viewBox="`0 0 ${W} ${H}`" role="img" :aria-label="aria">
      <g class="gd-scheme-grid">
        <line
          v-for="t in model.yt"
          :key="'gy' + t"
          :x1="ML"
          :x2="ML + PW"
          :y1="model.sy(t)"
          :y2="model.sy(t)"
        />
        <line
          v-for="t in model.xt"
          :key="'gx' + t"
          :x1="model.sx(t)"
          :x2="model.sx(t)"
          :y1="MT"
          :y2="MT + PH"
        />
      </g>
      <g class="gd-scheme-axis">
        <line :x1="ML" :y1="MT + PH" :x2="ML + PW" :y2="MT + PH" />
        <line :x1="ML" :y1="MT + PH" :x2="ML" :y2="MT" />
        <polygon
          :points="`${ML + PW},${MT + PH - 3.5} ${ML + PW + 7},${MT + PH} ${ML + PW},${MT + PH + 3.5}`"
        />
        <polygon :points="`${ML - 3.5},${MT + 6} ${ML},${MT - 2} ${ML + 3.5},${MT + 6}`" />
      </g>
      <g class="gd-scheme-tick">
        <text
          v-for="t in model.xt"
          :key="'tx' + t"
          :x="model.sx(t)"
          :y="MT + PH + 16"
          text-anchor="middle"
        >
          {{ fmt(t) }}
        </text>
        <text
          v-for="t in model.yt"
          :key="'ty' + t"
          :x="ML - 8"
          :y="model.sy(t) + 3.5"
          text-anchor="end"
        >
          {{ fmt(t) }}
        </text>
      </g>
      <text
        v-if="xLabel"
        class="gd-scheme-axis-title"
        :x="ML + PW / 2"
        :y="H - 8"
        text-anchor="middle"
      >
        {{ xLabel }}
      </text>
      <text
        v-if="yLabel"
        class="gd-scheme-axis-title"
        :transform="`translate(13 ${MT + PH / 2}) rotate(-90)`"
        text-anchor="middle"
      >
        {{ yLabel }}
      </text>
      <polyline
        v-for="(pl, i) in model.polylines"
        :key="'pl' + i"
        class="gd-scheme-line"
        :points="pl"
      />
      <text
        v-for="(e, i) in model.edges"
        :key="'el' + i"
        class="gd-scheme-edge"
        :x="e.x"
        :y="e.y"
        text-anchor="middle"
      >
        {{ e.text }}
      </text>
      <g v-for="(p, i) in model.placed" :key="'pt' + i">
        <circle class="gd-scheme-point" :cx="p.cx" :cy="p.cy" r="3.4" />
        <text
          v-if="p.label"
          class="gd-scheme-label"
          :x="p.lx"
          :y="p.ly"
          :text-anchor="p.anchor"
        >
          {{ p.label }}
        </text>
      </g>
    </svg>
  </div>
</template>