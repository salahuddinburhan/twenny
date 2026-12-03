<script setup lang="ts">
/**
 * One village map: walk with arrows / W A S D, press X next to Elder Hoot to talk.
 * Talking starts (or resumes) a Twenty Questions game for this map. Winning unlocks the next map;
 * after map 10 the final scene plays.
 */
import type { GameView, VillageProgress } from '~/utils/types'
import { LEVELS, levelOf } from '~/utils/levels'
import type { ElderMood } from '~/components/village/WorldScene.vue'

const route = useRoute()
const api = useApi()
const toast = useToast()
const sfx = useSfx()
const { celebrate } = useConfetti()

const n = Number(route.params.level)
if (!Number.isInteger(n) || n < 1 || n > LEVELS.length) {
  throw createError({ statusCode: 404, statusMessage: 'Map not found' })
}
const level = levelOf(n)
useHead({ title: `${level.name} · Village` })

const progress = ref<VillageProgress | null>(null)
const game = ref<GameView | null>(null)
const talking = ref(false)
const near = ref(false)
const busy = ref(false)
const happyFlash = ref(false)
const overlay = ref<'won' | 'lost' | 'final' | null>(null)
const stage = ref<HTMLElement | null>(null)
const scene = ref<{ press: (d: 'up' | 'down' | 'left' | 'right' | 'talk', down: boolean) => void } | null>(null)

try {
  progress.value = await api<VillageProgress>('/api/games/village')
  if (n > progress.value.unlocked) {
    toast.add({ title: 'That map is still locked.', description: 'Win the earlier maps first.', color: 'warning' })
    await navigateTo('/village')
  }
  const activeId = progress.value.active[String(n)]
  if (activeId) game.value = await api<GameView>(`/api/games/${activeId}`)
} catch (e) {
  toast.add({ title: errorMessage(e), color: 'error' })
}

const elderMood = computed<ElderMood>(() => {
  if (busy.value) return 'thinking'
  if (game.value?.status === 'won' || happyFlash.value) return 'happy'
  if (game.value?.status === 'lost') return 'sad'
  return 'idle'
})

// ---------- talking ----------
async function startTalking() {
  if (talking.value) return
  talking.value = true
  overlay.value = null
  if (!game.value || game.value.status !== 'playing') {
    try {
      game.value = await api<GameView>('/api/games', { method: 'POST', body: { mode: 'village', level: n } })
    } catch (e) {
      toast.add({ title: errorMessage(e), color: 'error' })
      talking.value = false
    }
  }
}

function leave() {
  talking.value = false
  ;(document.activeElement as HTMLElement | null)?.blur()
}

async function turn(body: Record<string, string>) {
  if (!game.value || busy.value) return
  busy.value = true
  sfx.startThinking()
  try {
    const next = await api<GameView>(`/api/games/${game.value.id}/turn`, { method: 'POST', body })
    sfx.stopThinking()
    if (next.status === 'playing') {
      const mood = moodFromGame(next)
      if (mood === 'yes' || mood === 'no' || mood === 'sometimes' || mood === 'unsure' || mood === 'hint' || mood === 'wrong') sfx.play(mood)
      if (mood === 'yes') {
        happyFlash.value = true
        setTimeout(() => (happyFlash.value = false), 1200)
      }
      if (next.hint_ready && !game.value.hint_ready) setTimeout(() => sfx.play('hintUnlock'), 700)
    }
    game.value = next
  } catch (e) {
    sfx.stopThinking()
    toast.add({ title: errorMessage(e), color: 'error' })
  } finally {
    sfx.stopThinking()
    busy.value = false
  }
}
const send = (mode: 'ask' | 'guess', text: string) => turn({ action: mode, text })
const hint = () => turn({ action: 'hint' })

// ---------- the end of a round ----------
watch(() => game.value?.status, async (now, before) => {
  if (before !== 'playing') return
  if (now === 'won') {
    sfx.play('win')
    celebrate()
    progress.value = await api<VillageProgress>('/api/games/village').catch(() => progress.value)
    setTimeout(() => {
      talking.value = false
      overlay.value = n === LEVELS.length ? 'final' : 'won'
      if (n < LEVELS.length) sfx.play('unlock')
    }, 1800)
  } else if (now === 'lost') {
    sfx.play('lose')
    setTimeout(() => {
      talking.value = false
      overlay.value = 'lost'
    }, 1400)
  }
})

// ---------- keys: Z leaves, F full screen ----------
function onKey(e: KeyboardEvent) {
  const el = e.target as HTMLElement | null
  const typing = !!el && (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA')
  if (typing) return
  if (e.code === 'KeyZ' && talking.value) {
    e.preventDefault()
    leave()
  } else if (e.code === 'KeyF') {
    e.preventDefault()
    toggleFullscreen()
  } else if (e.code === 'Escape' && talking.value) {
    leave()
  }
}
function toggleFullscreen() {
  if (document.fullscreenElement) void document.exitFullscreen()
  else void stage.value?.requestFullscreen?.().catch(() => {})
}
onMounted(() => window.addEventListener('keydown', onKey))
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKey)
  sfx.stopThinking()
})

const next = computed(() => (n < LEVELS.length ? levelOf(n + 1) : null))
</script>

<template>
  <div class="mx-auto max-w-5xl space-y-4">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <UButton to="/village" color="neutral" variant="ghost" icon="i-lucide-map" label="All maps" class="text-retro-cream" />
      <h1 class="retro-title text-2xl sm:text-3xl text-center">
        <span class="opacity-80 text-lg">Map {{ n }}:</span> {{ level.name }}
      </h1>
      <UButton color="neutral" variant="ghost" icon="i-lucide-maximize" label="Full screen (F)" class="text-retro-cream" @click="toggleFullscreen" />
    </div>

    <div ref="stage" class="stage" :class="{ talking }">
      <VillageWorldScene
        ref="scene"
        :level="level"
        :talking="talking"
        :elder-mood="elderMood"
        @talk="startTalking"
        @near="near = $event"
      />

      <Transition name="pop">
        <div v-if="!talking && !overlay" class="hint-pill">
          <template v-if="near"><kbd>X</kbd> Talk to Elder Hoot</template>
          <template v-else>Walk with <kbd>←↑↓→</kbd> / <kbd>WASD</kbd> and find Elder Hoot</template>
        </div>
      </Transition>

      <Transition name="slide">
        <div v-if="talking" class="chat-wrap">
          <VillageElderChat :game="game" :busy="busy" :intro="level.intro" @send="send" @hint="hint" @leave="leave" />
        </div>
      </Transition>

      <!-- round over -->
      <Transition name="pop">
        <div v-if="overlay === 'won'" class="card-overlay">
          <div class="end-card win">
            <p class="kicker">★ MAP CLEARED ★</p>
            <h2>Hoo-ray! It was {{ game?.answer }}!</h2>
            <p class="score score-digits">+{{ game?.score }} points</p>
            <p v-if="next">You unlocked <b>Map {{ next.n }}: {{ next.name }}</b>.</p>
            <div class="flex flex-wrap gap-3 justify-center">
              <UButton v-if="next" :to="`/village/${next.n}`" size="lg" class="btn-3d" icon="i-lucide-footprints" :label="`Go to ${next.name}`" />
              <UButton size="lg" color="neutral" variant="soft" icon="i-lucide-rotate-ccw" label="Play this map again" @click="startTalking" />
            </div>
          </div>
        </div>
        <div v-else-if="overlay === 'lost'" class="card-overlay">
          <div class="end-card lose">
            <p class="kicker">GAME OVER</p>
            <h2>Out of questions! It was {{ game?.answer }}.</h2>
            <p>Elder Hoot ruffles his feathers kindly: “Try again, little sprout. I'll think of something new!”</p>
            <div class="flex flex-wrap gap-3 justify-center">
              <UButton size="lg" class="btn-3d" icon="i-lucide-rotate-ccw" label="Try again" @click="startTalking" />
              <UButton to="/village" size="lg" color="neutral" variant="soft" icon="i-lucide-map" label="All maps" />
            </div>
          </div>
        </div>
      </Transition>

      <VillageFinalScene v-if="overlay === 'final'" :score="game?.score ?? 0" @close="overlay = null" />
    </div>

    <!-- touch controls -->
    <div v-if="!talking && !overlay" class="pad" aria-label="Touch controls">
      <div class="dpad">
        <button v-for="d in (['up', 'left', 'right', 'down'] as const)" :key="d" :class="d" :aria-label="`Walk ${d}`"
          @pointerdown.prevent="scene?.press(d, true)" @pointerup="scene?.press(d, false)" @pointerleave="scene?.press(d, false)" @pointercancel="scene?.press(d, false)">
          <UIcon :name="`i-lucide-chevron-${d}`" class="size-6" />
        </button>
      </div>
      <button class="talk-btn" :disabled="!near" @pointerdown.prevent="scene?.press('talk', true)">X<br><small>Talk</small></button>
    </div>
  </div>
</template>

<style scoped>
.stage {
  position: relative;
  border-radius: 24px;
  border: 6px solid #8a5a34;
  box-shadow: 0 8px 0 var(--color-retro-ink);
  background: #2b1b17;
  overflow: hidden;
}
.stage:fullscreen { display: grid; place-items: center; border: 0; border-radius: 0; background: #1b120f; }
.stage:fullscreen :deep(.world) { max-height: 100vh; width: auto; max-width: 100vw; border-radius: 0; }
.hint-pill {
  position: absolute; left: 50%; bottom: 14px; transform: translateX(-50%);
  padding: 6px 16px; border-radius: 999px; white-space: nowrap;
  background: rgba(255, 248, 232, 0.92); color: #2b1b17; font-weight: 800; font-size: 0.85rem;
  border: 3px solid #8a5a34;
}
.chat-wrap { position: absolute; left: 12px; right: 12px; bottom: 12px; max-width: 760px; margin: 0 auto; }
.card-overlay { position: absolute; inset: 0; display: grid; place-items: center; background: rgba(27, 18, 15, 0.55); padding: 16px; }
.end-card {
  max-width: 460px; text-align: center; display: grid; gap: 10px; padding: 22px;
  border-radius: 24px; background: #fff8e8; color: #2b1b17; border: 5px solid #f2b134; box-shadow: 0 8px 0 #2b1b17;
}
.end-card h2 { font-family: var(--font-display); font-size: 1.6rem; line-height: 1.15; }
.end-card .kicker { font-family: var(--font-display); letter-spacing: 0.25em; color: #c1440e; }
.end-card.lose { border-color: #c1440e; }
.end-card .score { font-size: 2rem; color: #e8702a; }
kbd { background: #f4e1c1; border: 1px solid #c9a77a; border-radius: 4px; padding: 0 5px; font-family: inherit; }

.pad { display: none; justify-content: space-between; align-items: center; padding: 0 8px; }
@media (pointer: coarse) { .pad { display: flex; } }
.dpad { display: grid; grid-template-areas: '. up .' 'left . right' '. down .'; gap: 4px; }
.dpad button, .talk-btn {
  width: 52px; height: 52px; border-radius: 14px; display: grid; place-items: center;
  background: #fff8e8; color: #2b1b17; border: 3px solid #8a5a34; box-shadow: 0 4px 0 #2b1b17; touch-action: none;
}
.dpad .up { grid-area: up; } .dpad .down { grid-area: down; } .dpad .left { grid-area: left; } .dpad .right { grid-area: right; }
.talk-btn { width: 72px; height: 72px; border-radius: 999px; background: #f2b134; font-family: var(--font-display); font-size: 1.4rem; line-height: 1; }
.talk-btn:disabled { opacity: 0.5; }

.pop-enter-active, .pop-leave-active { transition: opacity 0.25s, transform 0.25s; }
.pop-enter-from, .pop-leave-to { opacity: 0; transform: scale(0.96); }
.slide-enter-active, .slide-leave-active { transition: opacity 0.25s, transform 0.25s; }
.slide-enter-from, .slide-leave-to { opacity: 0; transform: translateY(24px); }

@media (max-width: 700px) {
  .chat-wrap { position: static; margin: 8px; }
}
</style>
