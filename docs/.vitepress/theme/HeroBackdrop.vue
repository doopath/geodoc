<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'

// Hero backdrop for the home layout: surveyor graph-paper grid + soft accent glow
// (pure CSS) and a geodetic-network canvas (stations joined by traverse legs).
// Mounted via the `home-hero-before` slot, so it only exists on layout:home pages.

const root = ref(null)
const canvas = ref(null)

const LINK = 110 // max traverse-leg length in px
const HOVER = 100 // cursor highlight radius in px

let ctx = null
let raf = 0
let W = 0
let H = 0
let pts = []
let pulses = []
let lineRgb = '15, 118, 110'
let dotColor = '#0f766e'
let reduced = null
const mouse = { x: -9999, y: -9999 }
const listeners = []

function on(target, type, fn) {
  target.addEventListener(type, fn)
  listeners.push([target, type, fn])
}

function readColors() {
  const cs = getComputedStyle(document.documentElement)
  lineRgb = cs.getPropertyValue('--gd-net-line-rgb').trim() || lineRgb
  dotColor = cs.getPropertyValue('--gd-accent').trim() || dotColor
}

function initPts() {
  const n = Math.max(14, Math.min(50, Math.round((W * H) / 26000)))
  pts = Array.from({ length: n }, () => ({
    x: Math.random() * W,
    y: Math.random() * H,
    vx: (Math.random() - 0.5) * 0.3,
    vy: (Math.random() - 0.5) * 0.3,
    mark: Math.random() < 0.25, // survey-station crosses among plain dots
  }))
}

function size() {
  const hero = root.value?.parentElement?.querySelector('.VPHero')
  const oldW = W
  const oldH = H
  W = root.value.clientWidth
  // Выше hero на высоких окнах: фон должен занимать весь первый экран, а не блок hero.
  H = Math.max(hero ? hero.offsetHeight : 560, window.innerHeight)
  root.value.style.height = `${H}px`
  const dpr = Math.min(window.devicePixelRatio || 1, 2)
  canvas.value.width = Math.round(W * dpr)
  canvas.value.height = Math.round(H * dpr)
  ctx = canvas.value.getContext('2d')
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
  if (oldW && oldH && pts.length) {
    for (const p of pts) {
      p.x *= W / oldW
      p.y *= H / oldH
    }
  } else {
    initPts()
  }
  if (reduced.matches) draw()
}

function step() {
  for (const p of pts) {
    p.x += p.vx
    p.y += p.vy
    if (p.x < -8) p.x = W + 8
    else if (p.x > W + 8) p.x = -8
    if (p.y < -8) p.y = H + 8
    else if (p.y > H + 8) p.y = -8
  }
  pulses = pulses.filter((pu) => (pu.r += 2.4, (pu.a -= 0.02)) > 0)
}

function draw() {
  ctx.clearRect(0, 0, W, H)
  ctx.lineWidth = 1
  for (let i = 0; i < pts.length; i++) {
    for (let j = i + 1; j < pts.length; j++) {
      const a = pts[i]
      const b = pts[j]
      const d = Math.hypot(a.x - b.x, a.y - b.y)
      if (d > LINK) continue
      let alpha = (1 - d / LINK) * 0.35
      const dh = Math.hypot((a.x + b.x) / 2 - mouse.x, (a.y + b.y) / 2 - mouse.y)
      if (dh < HOVER) alpha = Math.min(0.85, alpha + (1 - dh / HOVER) * 0.5)
      ctx.strokeStyle = `rgba(${lineRgb},${alpha.toFixed(3)})`
      ctx.beginPath()
      ctx.moveTo(a.x, a.y)
      ctx.lineTo(b.x, b.y)
      ctx.stroke()
    }
  }
  for (const p of pts) {
    const hot = Math.hypot(p.x - mouse.x, p.y - mouse.y) < HOVER
    if (p.mark) {
      ctx.strokeStyle = hot ? dotColor : `rgba(${lineRgb},0.6)`
      ctx.beginPath()
      ctx.moveTo(p.x - 4, p.y)
      ctx.lineTo(p.x + 4, p.y)
      ctx.moveTo(p.x, p.y - 4)
      ctx.lineTo(p.x, p.y + 4)
      ctx.stroke()
    } else {
      ctx.fillStyle = hot ? dotColor : `rgba(${lineRgb},0.5)`
      ctx.beginPath()
      ctx.arc(p.x, p.y, hot ? 2.4 : 1.6, 0, Math.PI * 2)
      ctx.fill()
    }
  }
  for (const pu of pulses) {
    ctx.strokeStyle = `rgba(${lineRgb},${Math.max(0, pu.a).toFixed(3)})`
    ctx.beginPath()
    ctx.arc(pu.x, pu.y, pu.r, 0, Math.PI * 2)
    ctx.stroke()
  }
}

function loop() {
  step()
  draw()
  raf = requestAnimationFrame(loop)
}

function stop() {
  if (raf) cancelAnimationFrame(raf)
  raf = 0
}

function start() {
  stop()
  // Reduced motion: one static frame plus cursor-hover redraws (user-triggered).
  if (reduced.matches) draw()
  else raf = requestAnimationFrame(loop)
}

onBeforeUnmount(() => {
  stop()
  for (const [t, ty, fn] of listeners) t.removeEventListener(ty, fn)
})

onMounted(() => {
  if (!root.value || !canvas.value) return
  reduced = window.matchMedia('(prefers-reduced-motion: reduce)')
  readColors()
  size()
  root.value.classList.add('on')

  on(window, 'resize', size)
  on(window, 'pointermove', (e) => {
    const r = canvas.value.getBoundingClientRect()
    mouse.x = e.clientX - r.left
    mouse.y = e.clientY - r.top
    if (reduced.matches) draw()
  })
  on(window, 'pointerout', (e) => {
    if (!e.relatedTarget) {
      mouse.x = -9999
      mouse.y = -9999
      if (reduced.matches) draw()
    }
  })
  on(window, 'pointerdown', (e) => {
    if (reduced.matches) return
    const r = canvas.value.getBoundingClientRect()
    pulses.push({ x: e.clientX - r.left, y: e.clientY - r.top, r: 2, a: 0.4 })
  })
  on(document, 'visibilitychange', () => (document.hidden ? stop() : start()))
  on(reduced, 'change', start)
  const mo = new MutationObserver(() => {
    readColors()
    if (reduced.matches) draw()
  })
  mo.observe(document.documentElement, { attributes: true, attributeFilter: ['class'] })
  onBeforeUnmount(() => mo.disconnect())
  start()
})
</script>

<template>
  <div ref="root" class="gd-bd" aria-hidden="true">
    <div class="gd-bd-glow"></div>
    <div class="gd-bd-grid"></div>
    <canvas ref="canvas" class="gd-bd-canvas"></canvas>
  </div>
</template>

<style scoped>
.gd-bd {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 0; /* JS sets it to max(hero, viewport); 0 keeps SSR layout stable */
  overflow: hidden;
  pointer-events: none;
  z-index: -1; /* behind hero text, above the page canvas background */
  opacity: 0;
  transition: opacity 0.8s ease;
}

.gd-bd.on {
  opacity: 1;
}

.gd-bd-glow {
  position: absolute;
  top: -200px;
  left: 50%;
  width: 840px;
  height: 560px;
  transform: translateX(-50%);
  background: radial-gradient(closest-side, var(--gd-glow), transparent 72%);
  animation: gd-bd-breathe 14s ease-in-out infinite alternate;
}

/* Two grid periods: 24px minor, 120px major (5 minor cells). */
.gd-bd-grid {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(var(--gd-grid-minor) 1px, transparent 1px),
    linear-gradient(90deg, var(--gd-grid-minor) 1px, transparent 1px),
    linear-gradient(var(--gd-grid-major) 1px, transparent 1px),
    linear-gradient(90deg, var(--gd-grid-major) 1px, transparent 1px);
  background-size:
    24px 24px,
    24px 24px,
    120px 120px,
    120px 120px;
  -webkit-mask-image: linear-gradient(to bottom, #000 calc(100% - 200px), transparent 100%);
  mask-image: linear-gradient(to bottom, #000 calc(100% - 200px), transparent 100%);
  animation: gd-bd-drift 90s linear infinite;
}

.gd-bd-canvas {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
}

/* Shift by one major period on both axes: seamless for minor and major layers. */
@keyframes gd-bd-drift {
  to {
    background-position:
      120px 120px,
      120px 120px,
      120px 120px,
      120px 120px;
  }
}

@keyframes gd-bd-breathe {
  from {
    opacity: 0.65;
    transform: translateX(-50%) scale(1);
  }
  to {
    opacity: 1;
    transform: translateX(-50%) scale(1.1);
  }
}
</style>