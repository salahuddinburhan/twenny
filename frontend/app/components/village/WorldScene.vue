<script setup lang="ts">
/**
 * The walking scene for Village Adventure: one map drawn on a canvas (all art is drawn in code).
 * Arrow keys / W A S D walk, X talks to Elder Hoot when you stand next to him.
 * The page handles Z (leave the conversation) and F (full screen).
 */
import { BLOCKED, COLS, ROWS, type Level } from '~/utils/levels'

export type ElderMood = 'idle' | 'happy' | 'sad' | 'thinking'

const props = defineProps<{
  level: Level
  /** While talking the player can't walk. */
  talking: boolean
  elderMood: ElderMood
}>()
const emit = defineEmits<{ talk: []; near: [boolean] }>()

const T = 32 // logical tile size in px
const W = COLS * T
const H = ROWS * T

const canvas = ref<HTMLCanvasElement | null>(null)
const sfx = useSfx()

// ---------- map helpers ----------
const at = (x: number, y: number) => props.level.rows[y]?.[x] ?? 'T'
function findTile(ch: string) {
  for (let y = 0; y < ROWS; y++) {
    const x = props.level.rows[y]!.indexOf(ch)
    if (x >= 0) return { x, y }
  }
  return { x: 1, y: 1 }
}
/** Small stable pseudo-random number per tile, so decorations don't flicker. */
const hash = (x: number, y: number, k = 0) => {
  const n = Math.sin(x * 127.1 + y * 311.7 + k * 74.7) * 43758.5453
  return n - Math.floor(n)
}
const blockedAt = (x: number, y: number) => BLOCKED.has(at(x, y))

// ---------- state ----------
const start = findTile('P')
const elderTile = findTile('E')
const player = reactive({ x: start.x + 0.5, y: start.y + 0.5, dir: 'down' as 'up' | 'down' | 'left' | 'right', walk: 0, moving: false })
const keys = new Set<string>()
const isNear = ref(false)

const KEYMAP: Record<string, 'up' | 'down' | 'left' | 'right'> = {
  ArrowUp: 'up', KeyW: 'up', ArrowDown: 'down', KeyS: 'down',
  ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right',
}

function typing(e: KeyboardEvent) {
  const el = e.target as HTMLElement | null
  return !!el && (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || el.isContentEditable)
}

function onKeyDown(e: KeyboardEvent) {
  if (typing(e)) return
  const dir = KEYMAP[e.code]
  if (dir) {
    keys.add(dir)
    e.preventDefault()
  } else if (e.code === 'KeyX' && !props.talking && isNear.value) {
    e.preventDefault()
    tryTalk()
  }
}
function onKeyUp(e: KeyboardEvent) {
  const dir = KEYMAP[e.code]
  if (dir) keys.delete(dir)
}

function tryTalk() {
  if (props.talking || !isNear.value) return
  // turn to face the elder
  const dx = elderTile.x + 0.5 - player.x
  const dy = elderTile.y + 0.5 - player.y
  player.dir = Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? 'right' : 'left') : dy > 0 ? 'down' : 'up'
  sfx.play('talk')
  emit('talk')
}

/** On-screen buttons (phones and tablets). */
function press(dir: 'up' | 'down' | 'left' | 'right' | 'talk', down: boolean) {
  if (dir === 'talk') {
    if (down) tryTalk()
    return
  }
  if (down) keys.add(dir)
  else keys.delete(dir)
}
defineExpose({ press })

// ---------- movement ----------
const R = 0.3 // player's foot radius in tiles
function hits(px: number, py: number) {
  for (let ty = Math.floor(py - R); ty <= Math.floor(py + R); ty++) {
    for (let tx = Math.floor(px - R); tx <= Math.floor(px + R); tx++) {
      if (!blockedAt(tx, ty)) continue
      const cx = Math.max(tx, Math.min(px, tx + 1))
      const cy = Math.max(ty, Math.min(py, ty + 1))
      if ((px - cx) ** 2 + (py - cy) ** 2 < R * R) return true
    }
  }
  return false
}

let stepTimer = 0
function update(dt: number) {
  let dx = 0
  let dy = 0
  if (!props.talking) {
    if (keys.has('left')) dx -= 1
    if (keys.has('right')) dx += 1
    if (keys.has('up')) dy -= 1
    if (keys.has('down')) dy += 1
  }
  player.moving = dx !== 0 || dy !== 0
  if (player.moving) {
    const len = Math.hypot(dx, dy)
    const speed = 4.2 * dt
    const mx = (dx / len) * speed
    const my = (dy / len) * speed
    if (!hits(player.x + mx, player.y)) player.x += mx // slide along walls
    if (!hits(player.x, player.y + my)) player.y += my
    player.dir = Math.abs(dx) >= Math.abs(dy) && dx !== 0 ? (dx > 0 ? 'right' : 'left') : dy > 0 ? 'down' : 'up'
    player.walk += dt * 10
    stepTimer -= dt
    if (stepTimer <= 0) {
      sfx.play('step')
      stepTimer = 0.28
    }
  } else {
    player.walk = 0
  }
  const near = Math.hypot(elderTile.x + 0.5 - player.x, elderTile.y + 0.5 - player.y) < 1.7
  if (near !== isNear.value) {
    isNear.value = near
    emit('near', near)
  }
  updateParticles(dt)
}

// ---------- particles ----------
interface P { x: number; y: number; vx: number; vy: number; life: number; size: number; hue: number; ph: number }
let particles: P[] = []
function spawn(): P {
  return { x: Math.random() * W, y: Math.random() * H, vx: 0, vy: 0, life: 1, size: 2 + Math.random() * 3, hue: Math.random(), ph: Math.random() * 6.28 }
}
function updateParticles(dt: number) {
  const kind = props.level.particles
  const want = kind === 'snow' ? 70 : kind === 'stars' ? 50 : kind === 'fireflies' ? 26 : 16
  while (particles.length < want) {
    const p = spawn()
    if (['snow', 'petals', 'leaves'].includes(kind)) p.y = -10 - Math.random() * H
    particles.push(p)
  }
  for (const p of particles) {
    p.ph += dt
    if (kind === 'snow') { p.vy = 22 + p.size * 6; p.vx = Math.sin(p.ph) * 10 }
    else if (kind === 'petals' || kind === 'leaves') { p.vy = 26; p.vx = 18 + Math.sin(p.ph * 2) * 22 }
    else if (kind === 'butterflies') { p.vx = Math.cos(p.ph * 0.7 + p.hue * 9) * 30; p.vy = Math.sin(p.ph * 1.3) * 22 }
    else if (kind === 'fireflies' || kind === 'spores' || kind === 'sparkles') { p.vx = Math.cos(p.ph * 0.6 + p.hue * 7) * 12; p.vy = Math.sin(p.ph * 0.9) * 10 - (kind === 'spores' ? 6 : 0) }
    else { p.vx = 0; p.vy = 0 }
    p.x += p.vx * dt
    p.y += p.vy * dt
    if (p.y > H + 12 || p.x > W + 12 || p.x < -12 || p.y < -H * 1.2) Object.assign(p, spawn(), { y: kind === 'snow' || kind === 'petals' || kind === 'leaves' ? -10 : Math.random() * H })
  }
}
function drawParticles(ctx: CanvasRenderingContext2D, t: number) {
  const kind = props.level.particles
  for (const p of particles) {
    ctx.save()
    if (kind === 'snow') {
      ctx.fillStyle = 'rgba(255,255,255,0.9)'
      ctx.beginPath(); ctx.arc(p.x, p.y, p.size * 0.6, 0, 6.28); ctx.fill()
    } else if (kind === 'petals') {
      ctx.translate(p.x, p.y); ctx.rotate(p.ph * 2)
      ctx.fillStyle = p.hue > 0.5 ? '#f9c3d5' : '#fbe0ea'
      ctx.beginPath(); ctx.ellipse(0, 0, p.size, p.size * 0.55, 0, 0, 6.28); ctx.fill()
    } else if (kind === 'leaves') {
      ctx.translate(p.x, p.y); ctx.rotate(p.ph * 3)
      ctx.fillStyle = p.hue > 0.6 ? '#e8702a' : p.hue > 0.3 ? '#c1440e' : '#f2b134'
      ctx.beginPath(); ctx.ellipse(0, 0, p.size * 1.2, p.size * 0.6, 0, 0, 6.28); ctx.fill()
    } else if (kind === 'butterflies') {
      const flap = Math.abs(Math.sin(t * 12 + p.ph * 5))
      ctx.translate(p.x, p.y)
      ctx.fillStyle = ['#f6a5c0', '#ffd36b', '#9fd3ff', '#ffffff'][Math.floor(p.hue * 4)]!
      ctx.beginPath(); ctx.ellipse(-3 * flap, 0, 3.5 * flap + 0.5, 4, 0, 0, 6.28); ctx.ellipse(3 * flap, 0, 3.5 * flap + 0.5, 4, 0, 0, 6.28); ctx.fill()
    } else if (kind === 'fireflies' || kind === 'stars' || kind === 'sparkles' || kind === 'spores') {
      const tw = 0.4 + 0.6 * Math.abs(Math.sin(t * 2 + p.ph * 3))
      const colour = kind === 'fireflies' ? '255,236,120' : kind === 'spores' ? '220,255,200' : '255,255,255'
      ctx.globalAlpha = tw
      const g = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, p.size * 2.5)
      g.addColorStop(0, `rgba(${colour},1)`); g.addColorStop(1, `rgba(${colour},0)`)
      ctx.fillStyle = g
      ctx.beginPath(); ctx.arc(p.x, p.y, p.size * 2.5, 0, 6.28); ctx.fill()
    }
    ctx.restore()
  }
}

// ---------- drawing: ground (cached) ----------
let ground: HTMLCanvasElement | null = null

function roundRect(ctx: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, r: number) {
  ctx.beginPath()
  ctx.roundRect(x, y, w, h, r)
}

function drawGround(): HTMLCanvasElement {
  const c = document.createElement('canvas')
  c.width = W
  c.height = H
  const ctx = c.getContext('2d')!
  const L = props.level
  for (let y = 0; y < ROWS; y++) {
    for (let x = 0; x < COLS; x++) {
      const ch = at(x, y)
      const px = x * T
      const py = y * T
      // base grass everywhere (paths and water draw over it)
      ctx.fillStyle = L.grass[(x + y) % 2]!
      ctx.fillRect(px, py, T, T)
      if (L.season !== 'winter' && hash(x, y) > 0.55) {
        ctx.fillStyle = 'rgba(0,0,0,0.06)'
        for (let i = 0; i < 3; i++) ctx.fillRect(px + hash(x, y, i) * 28, py + hash(x, y, i + 5) * 28, 2, 4)
      }
      if (ch === '=' || ch === 'P') {
        if (ch === '=' || at(x - 1, y) === '=' || at(x + 1, y) === '=' || at(x, y - 1) === '=' || at(x, y + 1) === '=') {
          if (ch === '=') {
            ctx.fillStyle = L.path
            roundRect(ctx, px + 1, py + 1, T - 2, T - 2, 8); ctx.fill()
            ctx.fillStyle = 'rgba(0,0,0,0.08)'
            ctx.fillRect(px + 6 + hash(x, y) * 14, py + 8 + hash(y, x) * 12, 4, 3)
          }
        }
      }
      if (ch === 's') {
        ctx.fillStyle = (x + y) % 2 ? '#f3dfaa' : '#eed79c'
        ctx.fillRect(px, py, T, T)
        if (hash(x, y) > 0.8) { ctx.fillStyle = '#f6a5c0'; ctx.beginPath(); ctx.arc(px + 16, py + 16, 3, 0, 6.28); ctx.fill() }
      }
      if (ch === '~' || ch === '#') {
        ctx.fillStyle = L.season === 'winter' ? '#b8dcf0' : '#4aa8d8'
        ctx.fillRect(px, py, T, T)
      }
      if (ch === '#') {
        ctx.fillStyle = '#a0703c'
        ctx.fillRect(px, py + 3, T, T - 6)
        ctx.fillStyle = '#7a5229'
        for (let i = 0; i < 4; i++) ctx.fillRect(px + i * 8, py + 3, 1.5, T - 6)
      }
      if (ch === 'f') {
        const cols = L.season === 'winter' ? ['#ffffff', '#cfe8ff'] : ['#ffffff', '#ffd36b', '#f6a5c0', '#c39bff']
        for (let i = 0; i < 4; i++) {
          const fx = px + 6 + hash(x, y, i) * 20
          const fy = py + 6 + hash(x, y, i + 9) * 20
          ctx.fillStyle = cols[i % cols.length]!
          for (let k = 0; k < 5; k++) { ctx.beginPath(); ctx.arc(fx + Math.cos(k * 1.256) * 2.5, fy + Math.sin(k * 1.256) * 2.5, 2, 0, 6.28); ctx.fill() }
          ctx.fillStyle = '#f2b134'; ctx.beginPath(); ctx.arc(fx, fy, 1.5, 0, 6.28); ctx.fill()
        }
      }
      if (ch === 'M') {
        const mx = px + 16, my = py + 20
        ctx.fillStyle = '#f4e1c1'; ctx.fillRect(mx - 3, my - 2, 6, 8)
        ctx.fillStyle = '#e85a4f'; ctx.beginPath(); ctx.arc(mx, my - 2, 9, Math.PI, 0); ctx.fill()
        ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(mx - 4, my - 6, 1.8, 0, 6.28); ctx.arc(mx + 3, my - 7, 1.5, 0, 6.28); ctx.fill()
      }
    }
  }
  // soft shore edge where grass meets water
  ctx.strokeStyle = 'rgba(255,255,255,0.35)'
  ctx.lineWidth = 2
  for (let y = 0; y < ROWS; y++) for (let x = 0; x < COLS; x++) {
    if (at(x, y) !== '~') continue
    const px = x * T, py = y * T
    if (at(x, y - 1) !== '~' && at(x, y - 1) !== '#') { ctx.beginPath(); ctx.moveTo(px, py + 1); ctx.lineTo(px + T, py + 1); ctx.stroke() }
  }
  return c
}

// ---------- drawing: objects (y-sorted every frame) ----------
interface Thing { y: number; draw: (ctx: CanvasRenderingContext2D, t: number) => void }

function shadow(ctx: CanvasRenderingContext2D, x: number, y: number, w: number) {
  ctx.fillStyle = 'rgba(0,0,0,0.18)'
  ctx.beginPath(); ctx.ellipse(x, y, w, w * 0.35, 0, 0, 6.28); ctx.fill()
}

function tree(ctx: CanvasRenderingContext2D, x: number, y: number, t: number) {
  const L = props.level
  const cx = x * T + 16
  const base = y * T + 30
  const sway = Math.sin(t * 1.3 + x) * 1.2
  shadow(ctx, cx, base, 13)
  ctx.fillStyle = '#7a4a28'
  ctx.fillRect(cx - 3, base - 14, 6, 14)
  if (L.season === 'winter') {
    ctx.fillStyle = '#2f6b4f'
    for (let i = 0; i < 3; i++) {
      ctx.beginPath(); ctx.moveTo(cx + sway, base - 44 + i * 9); ctx.lineTo(cx - 14 + i, base - 18 + i * 3); ctx.lineTo(cx + 14 - i, base - 18 + i * 3); ctx.fill()
    }
    ctx.fillStyle = '#ffffff'
    ctx.beginPath(); ctx.moveTo(cx + sway, base - 44); ctx.lineTo(cx - 6, base - 34); ctx.lineTo(cx + 6, base - 34); ctx.fill()
    return
  }
  const canopy = L.season === 'autumn' ? ['#e8702a', '#c1440e'] : L.particles === 'petals' ? ['#f6a5c0', '#e98aae'] : L.season === 'night' ? ['#2f5d43', '#264d37'] : ['#4f9a4a', '#3f8a3f']
  ctx.fillStyle = canopy[1]!
  ctx.beginPath(); ctx.arc(cx + sway, base - 24, 15, 0, 6.28); ctx.fill()
  ctx.fillStyle = canopy[0]!
  ctx.beginPath(); ctx.arc(cx - 5 + sway, base - 28, 10, 0, 6.28); ctx.arc(cx + 6 + sway, base - 26, 9, 0, 6.28); ctx.fill()
  if (L.particles === 'petals' || hash(x, y) > 0.7) {
    ctx.fillStyle = L.particles === 'petals' ? '#ffffff' : '#e85a4f' // blossom or apples
    for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.arc(cx - 8 + hash(x, y, i) * 16 + sway, base - 32 + hash(x, y, i + 3) * 14, 2.2, 0, 6.28); ctx.fill() }
  }
}

function bush(ctx: CanvasRenderingContext2D, x: number, y: number) {
  const cx = x * T + 16, base = y * T + 28
  shadow(ctx, cx, base, 12)
  ctx.fillStyle = props.level.season === 'winter' ? '#dfeaf1' : '#3f8a3f'
  ctx.beginPath(); ctx.arc(cx - 6, base - 8, 8, 0, 6.28); ctx.arc(cx + 6, base - 8, 8, 0, 6.28); ctx.arc(cx, base - 14, 9, 0, 6.28); ctx.fill()
  if (props.level.season !== 'winter') { ctx.fillStyle = '#f6a5c0'; ctx.beginPath(); ctx.arc(cx - 3, base - 15, 2, 0, 6.28); ctx.arc(cx + 6, base - 9, 2, 0, 6.28); ctx.fill() }
}

function rock(ctx: CanvasRenderingContext2D, x: number, y: number) {
  const cx = x * T + 16, base = y * T + 26
  shadow(ctx, cx, base, 11)
  ctx.fillStyle = '#9a9a9a'
  ctx.beginPath(); ctx.ellipse(cx, base - 7, 11, 9, 0, 0, 6.28); ctx.fill()
  ctx.fillStyle = '#b8b8b8'
  ctx.beginPath(); ctx.ellipse(cx - 3, base - 10, 5, 3, -0.4, 0, 6.28); ctx.fill()
  if (props.level.season === 'winter') { ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.ellipse(cx, base - 14, 8, 3, 0, 0, 6.28); ctx.fill() }
}

function fence(ctx: CanvasRenderingContext2D, x: number, y: number) {
  const px = x * T, py = y * T
  ctx.fillStyle = '#c89a62'
  ctx.fillRect(px, py + 12, T, 4)
  ctx.fillRect(px, py + 21, T, 4)
  ctx.fillStyle = '#a87a45'
  ctx.fillRect(px + 4, py + 6, 5, 24)
  ctx.fillRect(px + 22, py + 6, 5, 24)
}

function pumpkin(ctx: CanvasRenderingContext2D, x: number, y: number) {
  const cx = x * T + 16, base = y * T + 26
  shadow(ctx, cx, base, 11)
  ctx.fillStyle = '#e8702a'
  ctx.beginPath(); ctx.ellipse(cx - 5, base - 9, 6, 8, 0, 0, 6.28); ctx.ellipse(cx + 5, base - 9, 6, 8, 0, 0, 6.28); ctx.ellipse(cx, base - 9, 6, 9, 0, 0, 6.28); ctx.fill()
  ctx.fillStyle = '#3f8a3f'; ctx.fillRect(cx - 1.5, base - 21, 3, 5)
}

function lantern(ctx: CanvasRenderingContext2D, x: number, y: number, t: number) {
  const cx = x * T + 16, base = y * T + 30
  shadow(ctx, cx, base, 6)
  ctx.fillStyle = '#5a3a22'; ctx.fillRect(cx - 2, base - 30, 4, 30)
  const glow = 0.75 + Math.sin(t * 3 + x) * 0.15
  ctx.fillStyle = `rgba(255,${190 + Math.round(glow * 30)},80,1)`
  roundRect(ctx, cx - 7, base - 38, 14, 14, 4); ctx.fill()
  ctx.strokeStyle = '#b5302a'; ctx.lineWidth = 2; ctx.stroke()
}

/** Houses: every connected block of H cells is one house. */
const houses = computed(() => {
  const seen = new Set<string>()
  const out: { x: number; y: number; w: number; h: number }[] = []
  for (let y = 0; y < ROWS; y++) for (let x = 0; x < COLS; x++) {
    if (at(x, y) !== 'H' || seen.has(`${x},${y}`)) continue
    let w = 0
    while (at(x + w, y) === 'H') w++
    let h = 0
    while (at(x, y + h) === 'H') h++
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) seen.add(`${x + i},${y + j}`)
    out.push({ x, y, w, h })
  }
  return out
})

function house(ctx: CanvasRenderingContext2D, hx: number, hy: number, w: number, h: number, i: number) {
  const L = props.level
  const px = hx * T, py = hy * T, pw = w * T, ph = h * T
  const walls = ['#f4e1c1', '#ffe7d1', '#e7f0d8', '#fde2e4'][i % 4]!
  const roof = [L.accent, '#c1440e', '#2a9d8f', '#8a4fd1'][i % 4]!
  shadow(ctx, px + pw / 2, py + ph - 2, pw / 2)
  ctx.fillStyle = walls
  roundRect(ctx, px + 4, py + ph * 0.35, pw - 8, ph * 0.65 - 4, 4); ctx.fill()
  ctx.strokeStyle = 'rgba(0,0,0,0.25)'; ctx.lineWidth = 2; ctx.stroke()
  ctx.fillStyle = roof
  ctx.beginPath(); ctx.moveTo(px - 2, py + ph * 0.42); ctx.lineTo(px + pw / 2, py - 6); ctx.lineTo(px + pw + 2, py + ph * 0.42); ctx.closePath(); ctx.fill()
  ctx.stroke()
  if (L.season === 'winter') { ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.moveTo(px + 6, py + ph * 0.3); ctx.lineTo(px + pw / 2, py - 2); ctx.lineTo(px + pw - 6, py + ph * 0.3); ctx.lineTo(px + pw / 2, py + 8); ctx.fill() }
  // door + windows (windows glow at night)
  ctx.fillStyle = '#8a5a34'
  roundRect(ctx, px + pw / 2 - 7, py + ph - 22, 14, 18, 6); ctx.fill()
  ctx.fillStyle = L.sky ? '#ffd36b' : '#9fd3ff'
  ctx.fillRect(px + 10, py + ph * 0.5, 12, 10)
  ctx.fillRect(px + pw - 22, py + ph * 0.5, 12, 10)
}

function drawPlayer(ctx: CanvasRenderingContext2D, t: number) {
  const cx = player.x * T
  const feet = player.y * T + 6
  const bob = player.moving ? Math.abs(Math.sin(player.walk)) * 3 : Math.sin(t * 2) * 0.8
  shadow(ctx, cx, feet, 10)
  // feet
  ctx.fillStyle = '#c98b5a'
  const step = player.moving ? Math.sin(player.walk) * 3 : 0
  ctx.beginPath(); ctx.ellipse(cx - 5, feet - 2 + step * 0.3, 4, 3, 0, 0, 6.28); ctx.ellipse(cx + 5, feet - 2 - step * 0.3, 4, 3, 0, 0, 6.28); ctx.fill()
  // body
  const by = feet - 14 - bob
  ctx.fillStyle = '#ffe1b8'
  ctx.strokeStyle = '#2b1b17'
  ctx.lineWidth = 2
  ctx.beginPath(); ctx.ellipse(cx, by, 11, 12, 0, 0, 6.28); ctx.fill(); ctx.stroke()
  // scarf
  ctx.fillStyle = '#e8702a'
  ctx.fillRect(cx - 10, by + 3, 20, 4)
  // sprout on the head
  const sway = Math.sin(t * 4) * 0.25
  ctx.save(); ctx.translate(cx, by - 12); ctx.rotate(sway)
  ctx.strokeStyle = '#3f8a3f'; ctx.lineWidth = 2
  ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, -7); ctx.stroke()
  ctx.fillStyle = '#6cc14a'
  ctx.beginPath(); ctx.ellipse(-4, -8, 4, 2.2, -0.5, 0, 6.28); ctx.ellipse(4, -8, 4, 2.2, 0.5, 0, 6.28); ctx.fill()
  ctx.restore()
  // face (none from behind)
  if (player.dir !== 'up') {
    const look = player.dir === 'left' ? -3 : player.dir === 'right' ? 3 : 0
    const blink = (t % 4) < 0.12
    ctx.fillStyle = '#2b1b17'
    if (blink) { ctx.fillRect(cx - 5 + look, by - 2, 4, 1.5); ctx.fillRect(cx + 1 + look, by - 2, 4, 1.5) }
    else { ctx.beginPath(); ctx.arc(cx - 3.5 + look, by - 2, 1.8, 0, 6.28); ctx.arc(cx + 3.5 + look, by - 2, 1.8, 0, 6.28); ctx.fill() }
    ctx.fillStyle = 'rgba(232,112,42,0.45)'
    ctx.beginPath(); ctx.arc(cx - 7 + look, by + 1, 2, 0, 6.28); ctx.arc(cx + 7 + look, by + 1, 2, 0, 6.28); ctx.fill()
  }
}

function drawElder(ctx: CanvasRenderingContext2D, t: number) {
  const L = props.level
  const mood = props.elderMood
  const cx = elderTile.x * T + 16
  const feet = elderTile.y * T + 28
  const hop = mood === 'happy' ? Math.abs(Math.sin(t * 8)) * 5 : 0
  const droop = mood === 'sad' ? 3 : 0
  const by = feet - 15 - hop + droop
  shadow(ctx, cx, feet, 12)
  // body + belly
  ctx.fillStyle = '#8a5a34'
  ctx.strokeStyle = '#2b1b17'; ctx.lineWidth = 2
  ctx.beginPath(); ctx.ellipse(cx, by, 13, 15, 0, 0, 6.28); ctx.fill(); ctx.stroke()
  ctx.fillStyle = '#e9c99a'
  ctx.beginPath(); ctx.ellipse(cx, by + 4, 8, 9, 0, 0, 6.28); ctx.fill()
  ctx.strokeStyle = '#c9a77a'; ctx.lineWidth = 1
  for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.arc(cx, by + i * 3, 4, 0.3, Math.PI - 0.3); ctx.stroke() }
  // wings
  const flap = mood === 'happy' ? Math.sin(t * 16) * 0.5 : 0
  ctx.fillStyle = '#734a2a'
  ctx.save(); ctx.translate(cx - 12, by); ctx.rotate(0.3 - flap); ctx.beginPath(); ctx.ellipse(0, 0, 4, 9, 0, 0, 6.28); ctx.fill(); ctx.restore()
  ctx.save(); ctx.translate(cx + 12, by); ctx.rotate(-0.3 + flap); ctx.beginPath(); ctx.ellipse(0, 0, 4, 9, 0, 0, 6.28); ctx.fill(); ctx.restore()
  // eyes
  const ey = by - 7
  ctx.fillStyle = '#fff'; ctx.strokeStyle = '#2b1b17'; ctx.lineWidth = 1.5
  ctx.beginPath(); ctx.arc(cx - 5, ey, 5, 0, 6.28); ctx.fill(); ctx.stroke()
  ctx.beginPath(); ctx.arc(cx + 5, ey, 5, 0, 6.28); ctx.fill(); ctx.stroke()
  ctx.fillStyle = '#2b1b17'
  const blink = (t % 5) < 0.15
  if (mood === 'happy' || blink) {
    ctx.lineWidth = 2
    ctx.beginPath(); ctx.arc(cx - 5, ey + 1, 3, Math.PI * 1.1, Math.PI * 1.9); ctx.stroke()
    ctx.beginPath(); ctx.arc(cx + 5, ey + 1, 3, Math.PI * 1.1, Math.PI * 1.9); ctx.stroke()
  } else {
    const lx = mood === 'thinking' ? 1.5 : (player.x * T - cx) / 200
    const ly = mood === 'thinking' ? -2 : mood === 'sad' ? 1.5 : (player.y * T - by) / 200
    ctx.beginPath(); ctx.arc(cx - 5 + lx, ey + ly, 2.2, 0, 6.28); ctx.arc(cx + 5 + lx, ey + ly, 2.2, 0, 6.28); ctx.fill()
  }
  if (mood === 'sad') { ctx.strokeStyle = '#2b1b17'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(cx - 9, ey - 7); ctx.lineTo(cx - 2, ey - 5); ctx.moveTo(cx + 9, ey - 7); ctx.lineTo(cx + 2, ey - 5); ctx.stroke() }
  // beak
  ctx.fillStyle = '#f2b134'
  ctx.beginPath(); ctx.moveTo(cx - 2.5, ey + 3); ctx.lineTo(cx + 2.5, ey + 3); ctx.lineTo(cx, ey + 7); ctx.fill()
  // ear tufts + hat (colour changes per map)
  ctx.fillStyle = '#734a2a'
  ctx.beginPath(); ctx.moveTo(cx - 11, by - 11); ctx.lineTo(cx - 13, by - 20); ctx.lineTo(cx - 6, by - 13); ctx.fill()
  ctx.beginPath(); ctx.moveTo(cx + 11, by - 11); ctx.lineTo(cx + 13, by - 20); ctx.lineTo(cx + 6, by - 13); ctx.fill()
  ctx.fillStyle = L.hat
  ctx.beginPath(); ctx.ellipse(cx, by - 14, 11, 3, 0, 0, 6.28); ctx.fill()
  ctx.beginPath(); ctx.moveTo(cx - 7, by - 14); ctx.quadraticCurveTo(cx, by - 32, cx + 7, by - 14); ctx.fill()
  ctx.fillStyle = '#f2b134'
  ctx.beginPath(); ctx.arc(cx + 1, by - 27, 2.2, 0, 6.28); ctx.fill()
  // thinking dots
  if (mood === 'thinking') {
    ctx.fillStyle = '#fff'
    for (let i = 0; i < 3; i++) {
      const a = 0.3 + 0.7 * Math.abs(Math.sin(t * 4 - i * 0.6))
      ctx.globalAlpha = a
      ctx.beginPath(); ctx.arc(cx + 16 + i * 6, by - 24 - i * 3, 2.5 + i * 0.5, 0, 6.28); ctx.fill()
    }
    ctx.globalAlpha = 1
  }
}

function drawPrompt(ctx: CanvasRenderingContext2D, t: number) {
  if (!isNear.value || props.talking) return
  const cx = elderTile.x * T + 16
  const y = elderTile.y * T - 34 + Math.sin(t * 4) * 2
  ctx.fillStyle = '#fff8e8'
  ctx.strokeStyle = '#2b1b17'; ctx.lineWidth = 2
  roundRect(ctx, cx - 30, y - 12, 60, 20, 10); ctx.fill(); ctx.stroke()
  ctx.fillStyle = '#2b1b17'
  ctx.font = 'bold 11px Nunito, sans-serif'
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  ctx.fillText('X  Talk', cx, y - 1)
}

function frame(ctx: CanvasRenderingContext2D, t: number) {
  ground ??= drawGround()
  ctx.clearRect(0, 0, W, H)
  ctx.drawImage(ground, 0, 0)
  // water shimmer
  ctx.strokeStyle = 'rgba(255,255,255,0.45)'
  ctx.lineWidth = 1.5
  for (let y = 0; y < ROWS; y++) for (let x = 0; x < COLS; x++) {
    if (at(x, y) !== '~') continue
    const o = Math.sin(t * 1.5 + x * 0.9 + y * 0.6) * 5
    ctx.beginPath(); ctx.moveTo(x * T + 8 + o, y * T + 12); ctx.lineTo(x * T + 16 + o, y * T + 12); ctx.stroke()
  }
  // y-sorted things
  const things: Thing[] = []
  for (let y = 0; y < ROWS; y++) for (let x = 0; x < COLS; x++) {
    const ch = at(x, y)
    if (ch === 'T') things.push({ y: y + 0.9, draw: (c, tt) => tree(c, x, y, tt) })
    else if (ch === 'o') things.push({ y: y + 0.9, draw: (c) => bush(c, x, y) })
    else if (ch === 'r') things.push({ y: y + 0.8, draw: (c) => rock(c, x, y) })
    else if (ch === 'F') things.push({ y: y + 0.8, draw: (c) => fence(c, x, y) })
    else if (ch === 'p') things.push({ y: y + 0.8, draw: (c) => pumpkin(c, x, y) })
    else if (ch === 'L') things.push({ y: y + 0.9, draw: (c, tt) => lantern(c, x, y, tt) })
  }
  houses.value.forEach((h, i) => things.push({ y: h.y + h.h - 0.1, draw: (c) => house(c, h.x, h.y, h.w, h.h, i) }))
  things.push({ y: elderTile.y + 0.85, draw: drawElder })
  things.push({ y: player.y + 0.2, draw: drawPlayer })
  things.sort((a, b) => a.y - b.y)
  for (const th of things) th.draw(ctx, t)

  // sky tint, then glows on top
  const sky = props.level.sky
  if (sky) {
    ctx.fillStyle = sky === 'night' ? 'rgba(20,24,70,0.42)' : 'rgba(90,60,120,0.22)'
    ctx.fillRect(0, 0, W, H)
    ctx.globalCompositeOperation = 'lighter'
    for (let y = 0; y < ROWS; y++) for (let x = 0; x < COLS; x++) {
      if (at(x, y) !== 'L') continue
      const g = ctx.createRadialGradient(x * T + 16, y * T - 2, 2, x * T + 16, y * T - 2, 46)
      g.addColorStop(0, 'rgba(255,190,90,0.45)'); g.addColorStop(1, 'rgba(255,190,90,0)')
      ctx.fillStyle = g; ctx.fillRect(x * T - 30, y * T - 48, 92, 92)
    }
    ctx.globalCompositeOperation = 'source-over'
  }
  drawParticles(ctx, t)
  drawPrompt(ctx, t)
}

// ---------- loop ----------
let raf = 0
onMounted(() => {
  const el = canvas.value!
  const dpr = Math.min(window.devicePixelRatio || 1, 2)
  el.width = W * dpr
  el.height = H * dpr
  const ctx = el.getContext('2d')!
  ctx.scale(dpr, dpr)
  let last = performance.now()
  const loop = (now: number) => {
    const dt = Math.min((now - last) / 1000, 0.05)
    last = now
    update(dt)
    frame(ctx, now / 1000)
    raf = requestAnimationFrame(loop)
  }
  raf = requestAnimationFrame(loop)
  window.addEventListener('keydown', onKeyDown)
  window.addEventListener('keyup', onKeyUp)
  window.addEventListener('blur', () => keys.clear())
})
onBeforeUnmount(() => {
  cancelAnimationFrame(raf)
  window.removeEventListener('keydown', onKeyDown)
  window.removeEventListener('keyup', onKeyUp)
})
watch(() => props.talking, (now) => { if (now) keys.clear() })
</script>

<template>
  <canvas
    ref="canvas"
    class="world"
    role="img"
    :aria-label="`${level.name}: a village map. Walk with the arrow keys or W A S D, and press X next to Elder Hoot to talk.`"
  />
</template>

<style scoped>
.world {
  display: block;
  width: 100%;
  aspect-ratio: 24 / 14;
  border-radius: 18px;
  background: #82c75e;
}
</style>
