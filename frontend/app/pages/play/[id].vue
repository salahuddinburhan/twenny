<script setup lang="ts">
/**
 * The game screen: Retro '70s TV Quiz. Everything shown comes from the API's view of the
 * game (Store.view()); the secret only appears once the engine sends `answer` at the end.
 */
import type { GameView } from '~/utils/types'

useHead({ title: 'On air' })

const route = useRoute()
const api = useApi()
const toast = useToast()
const { celebrate } = useConfetti()
const sfx = useSfx()
onBeforeUnmount(() => sfx.stopThinking())

const game = ref<GameView | null>(null)
const mode = ref<'ask' | 'guess'>('ask')
const text = ref('')
const busy = ref(false)
const starting = ref(false)
const revealed = ref(false) // the secret card has flipped
const hintUnlocking = ref(false)
const transcript = ref<HTMLElement | null>(null)
const input = ref<{ inputRef?: HTMLInputElement } | null>(null)

try {
  game.value = await api<GameView>(`/api/games/${route.params.id}`)
  revealed.value = game.value.status !== 'playing'
} catch (e) {
  toast.add({ title: errorMessage(e, 'Game not found.'), color: 'error' })
  await navigateTo('/')
}

const playing = computed(() => game.value?.status === 'playing')
const mood = computed<HostMood>(() => (busy.value ? 'thinking' : moodFromGame(game.value)))
const bubble = computed(() => bubbleText(mood.value, game.value))
const bubbleKey = computed(() => `${game.value?.used}-${mood.value}`)
const length = computed(() => text.value.trim().length)
const tooLong = computed(() => text.value.length > 200)

// ---------- the big moments ----------
watch(
  () => game.value?.status,
  (now, before) => {
    if (before !== 'playing') return
    if (now === 'won') {
      revealed.value = true
      celebrate()
      sfx.play('win')
    } else if (now === 'lost') {
      sfx.play('lose')
      setTimeout(() => (revealed.value = true), 1000) // dramatic pause before the reveal
    }
  },
)

watch(
  () => game.value?.hint_ready,
  (ready, before) => {
    if (ready && before === false) {
      hintUnlocking.value = true
      setTimeout(() => sfx.play('hintUnlock'), 700) // after the host's answer sound
      toast.add({ title: 'Hint unlocked!', description: 'The host can give you one hint.', icon: 'i-lucide-lightbulb', color: 'warning' })
      setTimeout(() => (hintUnlocking.value = false), 2000)
    }
  },
)

watch(
  () => game.value?.history.length,
  async () => {
    await nextTick()
    if (transcript.value) transcript.value.scrollTop = transcript.value.scrollHeight
  },
  { immediate: true },
)

// ---------- turns ----------
async function send(action: 'ask' | 'guess' | 'hint') {
  if (!game.value || busy.value || !playing.value) return
  if (action !== 'hint' && (length.value < 2 || length.value > 200)) {
    toast.add({ title: 'Type between 2 and 200 characters.', color: 'warning' })
    return
  }
  busy.value = true
  sfx.play('click')
  sfx.startThinking()
  try {
    const next = await api<GameView>(`/api/games/${game.value.id}/turn`, {
      method: 'POST',
      body: action === 'hint' ? { action } : { action, text: text.value.trim() },
    })
    sfx.stopThinking()
    answerSound(next)
    game.value = next
    if (action !== 'hint') text.value = ''
  } catch (e) {
    sfx.stopThinking()
    sfx.play('wrong')
    toast.add({ title: errorMessage(e), color: 'error' })
  } finally {
    sfx.stopThinking()
    busy.value = false
    if (playing.value) nextTick(() => input.value?.inputRef?.focus())
  }
}

/** The host's reply as a sound. Win and lose have their own big moments (see the status watcher). */
function answerSound(next: GameView) {
  if (next.status !== 'playing') return
  const mood = moodFromGame(next)
  if (mood === 'yes' || mood === 'no' || mood === 'sometimes' || mood === 'unsure' || mood === 'hint' || mood === 'wrong') {
    sfx.play(mood)
  }
  const left = next.max - next.used
  if (left > 0 && left <= 3) setTimeout(() => sfx.play('warning'), 650) // the clock is running out!
}

async function playAgain() {
  sfx.play('start')
  starting.value = true
  try {
    const next = await api<GameView>('/api/games', { method: 'POST' })
    await navigateTo(`/play/${next.id}`)
  } catch (e) {
    toast.add({ title: errorMessage(e), color: 'error' })
  } finally {
    starting.value = false
  }
}

function lineKind(line: { who: string; text: string }) {
  // The engine records guesses as "Is it …?", the same as many questions, so player lines share one style.
  return line.who === 'you' ? 'player' : moodFromHostLine(line.text)
}
</script>

<template>
  <div v-if="game" class="game" :class="`is-${game.status}`">
    <!-- top bar -->
    <header class="top">
      <span class="category">Category: <strong>{{ game.category }}</strong></span>
      <span class="counter score-digits" :aria-label="`${game.used} of ${game.max} turns used`">
        {{ String(game.used).padStart(2, '0') }}/{{ game.max }}
      </span>
    </header>

    <GameTurnLights class="lights" :used="game.used" :max="game.max" :state="game.status" />

    <!-- the stage -->
    <section class="stage" :data-mood="mood">
      <div class="drape left" aria-hidden="true" />
      <div class="drape right" aria-hidden="true" />

      <div v-if="game.status === 'won'" class="banner">★ WINNER! ★</div>
      <div v-else-if="game.status === 'lost'" class="banner sad">WAH-WAH-WAAAH…</div>

      <p :key="bubbleKey" class="bubble" :data-mood="mood" aria-live="polite">{{ bubble }}</p>

      <GameHostAvatar class="host" :mood="mood" />

      <GameFlipCard class="secret" :flipped="revealed">
        <template #front><span class="question-mark">?</span></template>
        <template #back>
          <small class="answer-label">The answer is</small>
          <strong class="answer">{{ game.answer }}</strong>
          <span v-if="game.status === 'won'" class="card-score score-digits">
            SCORE <NumberTicker :value="game.score ?? 0" :delay="600" />
          </span>
          <span v-else class="card-note">Better luck next time!</span>
        </template>
      </GameFlipCard>
    </section>

    <!-- transcript -->
    <section class="transcript retro-panel-dark">
      <h2 class="transcript-title">ON-AIR TRANSCRIPT</h2>
      <ol ref="transcript" class="lines">
        <li v-if="!game.history.length" class="empty">The studio is quiet… ask your first yes/no question!</li>
        <li v-for="(line, i) in game.history" :key="i" class="line" :class="[line.who, lineKind(line)]">
          <span class="who">{{ line.who === 'you' ? 'YOU' : 'HOST' }}</span>
          <span class="text">{{ transcriptText(line) }}</span>
        </li>
      </ol>
    </section>

    <!-- controls -->
    <form v-if="playing" class="controls" @submit.prevent="send(mode)">
      <div class="toggle" role="tablist" aria-label="Ask or guess">
        <button type="button" role="tab" :aria-selected="mode === 'ask'" :class="{ on: mode === 'ask' }" :disabled="busy" @click="mode = 'ask'">Ask</button>
        <button type="button" role="tab" :aria-selected="mode === 'guess'" :class="{ on: mode === 'guess' }" :disabled="busy" @click="mode = 'guess'">Guess</button>
      </div>
      <UInput
        ref="input"
        v-model="text"
        class="entry"
        size="xl"
        maxlength="200"
        autocomplete="off"
        :disabled="busy"
        :placeholder="mode === 'ask' ? 'Ask a yes/no question…' : 'Type your guess…'"
        :aria-label="mode === 'ask' ? 'Your question' : 'Your guess'"
      />
      <span class="chars" :class="{ bad: tooLong || (length > 0 && length < 2) }">{{ length }}/200</span>
      <UButton type="submit" size="xl" class="btn-3d send" :loading="busy" :label="mode === 'ask' ? 'Ask!' : 'Guess!'" />
      <UButton
        size="xl"
        color="warning"
        class="btn-3d hint"
        :class="{ unlocking: hintUnlocking }"
        icon="i-lucide-lightbulb"
        label="Hint"
        :disabled="busy || !game.hint_ready"
        :title="game.hint_ready ? 'Use your one hint (counts as a turn)' : 'Unlocks after 10 turns, once per game'"
        @click="send('hint')"
      />
      <p class="rules">2–200 characters · hint unlocks after 10 turns · guesses count as turns</p>
    </form>

    <div v-else class="controls end">
      <UButton size="xl" class="btn-3d" icon="i-lucide-play" label="Play again" :loading="starting" @click="playAgain" />
      <UButton size="xl" color="secondary" class="btn-3d" icon="i-lucide-trophy" label="Leaderboard" to="/leaderboard" />
      <UButton size="xl" color="neutral" variant="link" class="lobby-link" label="Back to lobby" to="/" />
    </div>
  </div>
</template>

<style scoped>
.game {
  display: grid;
  gap: 18px;
  grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr);
  grid-template-areas: 'top top' 'lights lights' 'stage transcript' 'controls transcript';
  color: var(--color-retro-cream);
}
.top { grid-area: top; display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
.lights { grid-area: lights; }
.stage { grid-area: stage; }
.transcript { grid-area: transcript; }
.controls { grid-area: controls; }

.category {
  background: var(--color-retro-teal);
  padding: 6px 18px;
  border-radius: 999px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  border: 3px solid var(--color-retro-bg);
}
.counter {
  font-size: 1.5rem;
  background: var(--color-retro-ink);
  color: var(--color-retro-orange);
  padding: 2px 14px;
  border-radius: 8px;
  border: 3px solid var(--color-retro-mustard);
}

/* ---------- stage ---------- */
.stage {
  position: relative;
  overflow: hidden;
  min-height: 420px;
  display: grid;
  grid-template-areas: 'bubble bubble' 'host card';
  gap: 16px;
  place-items: center;
  padding: 72px 48px 28px;
  border: 6px solid var(--color-retro-mustard);
  border-radius: 28px 28px 10px 10px;
  background: radial-gradient(ellipse at 50% 115%, rgba(232, 112, 42, 0.45), transparent 60%), linear-gradient(#3d261d, #24160f);
  box-shadow: 0 8px 0 var(--color-retro-ink);
}
.stage::after {
  content: '';
  position: absolute;
  inset: 0;
  z-index: 1;
  background: rgba(0, 0, 0, 0.65);
  opacity: 0;
  transition: opacity 1s;
  pointer-events: none;
}
.is-lost .stage::after { opacity: 1; }

.drape {
  position: absolute;
  top: 0;
  bottom: 0;
  width: 34px;
  z-index: 2;
  background: repeating-linear-gradient(90deg, #8c1c0c 0 10px, #b8321a 10px 20px);
  box-shadow: 0 0 20px rgba(0, 0, 0, 0.6);
  transition: width 1.1s cubic-bezier(0.5, 0, 0.3, 1);
}
.drape.left { left: 0; }
.drape.right { right: 0; }
.is-lost .drape { width: 22%; }

.bubble {
  grid-area: bubble;
  position: relative;
  z-index: 2;
  max-width: 100%;
  text-align: center;
  background: var(--color-retro-cream);
  color: var(--color-retro-bg);
  font-family: var(--font-display);
  font-size: 1.35rem;
  padding: 12px 22px;
  border-radius: 22px;
  border: 4px solid var(--color-retro-bg);
  box-shadow: 5px 5px 0 var(--color-retro-orange);
  animation: pop 0.35s cubic-bezier(0.2, 1.6, 0.4, 1);
  transition: opacity 0.3s;
}
.bubble::after {
  content: '';
  position: absolute;
  left: 30%;
  bottom: -18px;
  border: 10px solid transparent;
  border-top-color: var(--color-retro-bg);
}
.bubble[data-mood='yes'], .bubble[data-mood='correct'] { background: var(--color-retro-teal); color: #fff; }
.bubble[data-mood='no'], .bubble[data-mood='wrong'] { background: var(--color-retro-rust); color: #fff; }
.bubble[data-mood='sometimes'] { background: var(--color-retro-mustard); }
.bubble[data-mood='hint'] { background: #fff6c8; font-size: 1.05rem; }
.is-won .bubble, .is-lost .bubble { opacity: 0; }
@keyframes pop { from { transform: scale(0.6); opacity: 0; } to { transform: scale(1); opacity: 1; } }

.host { grid-area: host; position: relative; z-index: 0; }
.secret { grid-area: card; position: relative; z-index: 3; }
.is-lost .secret { filter: drop-shadow(0 0 30px rgba(255, 246, 200, 0.6)); }

.question-mark {
  font-family: var(--font-score);
  font-size: 4.2rem;
  color: var(--color-retro-rust);
  text-shadow: 3px 3px 0 var(--color-retro-cream);
}
.answer-label { text-transform: uppercase; letter-spacing: 0.15em; font-weight: 800; color: var(--color-retro-rust); font-size: 0.75rem; }
.answer { font-family: var(--font-display); font-size: 2rem; color: var(--color-retro-teal); text-transform: capitalize; line-height: 1.1; }
.card-score { color: var(--color-retro-orange); font-size: 1.1rem; }
.card-note { font-weight: 800; color: var(--color-retro-rust); }

.banner {
  position: absolute;
  top: 14px;
  left: 50%;
  z-index: 4;
  white-space: nowrap;
  font-family: var(--font-display);
  font-size: clamp(1.5rem, 4vw, 2.3rem);
  color: var(--color-retro-mustard);
  background: var(--color-retro-rust);
  padding: 4px 26px;
  border: 4px solid var(--color-retro-mustard);
  border-radius: 12px;
  text-shadow: 3px 3px 0 var(--color-retro-bg);
  transform: translateX(-50%) rotate(-3deg);
  animation: drop 0.7s cubic-bezier(0.2, 1.6, 0.4, 1);
}
.banner.sad { background: var(--color-retro-bg); animation-duration: 1.1s; }
@keyframes drop {
  from { transform: translate(-50%, -140px) rotate(-8deg); }
  to { transform: translateX(-50%) rotate(-3deg); }
}

/* ---------- transcript ---------- */
.transcript { padding: 16px; display: flex; flex-direction: column; min-height: 0; }
.transcript-title { font-family: var(--font-display); color: var(--color-retro-mustard); letter-spacing: 0.1em; margin-bottom: 10px; }
.lines { list-style: none; margin: 0; padding: 0 4px 0 0; overflow-y: auto; max-height: 520px; display: flex; flex-direction: column; gap: 8px; }
.empty { opacity: 0.8; font-style: italic; }
.line { display: flex; flex-direction: column; max-width: 88%; }
.line.you { align-self: flex-end; text-align: right; }
.who { font-size: 0.68rem; letter-spacing: 0.14em; opacity: 0.75; }
.text { padding: 8px 14px; border-radius: 14px; font-weight: 700; }
.line.host .text { background: var(--color-retro-cream); color: var(--color-retro-bg); border-bottom-left-radius: 3px; }
.line.you .text { background: var(--color-retro-teal); color: #fff; border-bottom-right-radius: 3px; }
.line.host.yes .text, .line.host.correct .text { background: var(--color-retro-mustard); }
.line.host.no .text, .line.host.wrong .text, .line.host.lose .text { background: var(--color-retro-rust); color: #fff; }
.line.host.hint .text { background: #fff6c8; }

/* ---------- controls ---------- */
.controls {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  background: var(--color-retro-panel);
  padding: 14px;
  border-radius: 18px;
  border: 4px solid var(--color-retro-teal);
}
.toggle { display: inline-flex; }
.toggle button {
  border: 3px solid var(--color-retro-bg);
  background: var(--color-retro-cream);
  color: var(--color-retro-bg);
  padding: 8px 16px;
  font-weight: 800;
}
.toggle button:first-child { border-radius: 999px 0 0 999px; }
.toggle button:last-child { border-radius: 0 999px 999px 0; }
.toggle button.on { background: var(--color-retro-orange); color: #fff; }
.toggle button:disabled { opacity: 0.6; cursor: not-allowed; }
.entry { flex: 1 1 220px; min-width: 0; }
.chars { font-size: 0.8rem; opacity: 0.75; min-width: 52px; }
.chars.bad { color: var(--color-retro-mustard); opacity: 1; font-weight: 800; }
.rules { flex-basis: 100%; font-size: 0.75rem; opacity: 0.7; margin: 0; }
.hint.unlocking { animation: unlock 0.9s cubic-bezier(0.2, 1.6, 0.4, 1) 2; }
@keyframes unlock {
  0% { transform: scale(1) rotate(0); }
  30% { transform: scale(1.25) rotate(-8deg); }
  60% { transform: scale(0.95) rotate(6deg); }
  100% { transform: scale(1) rotate(0); }
}
.end { justify-content: center; }
.lobby-link { color: var(--color-retro-mustard); }

/* ---------- small screens ---------- */
@media (max-width: 900px) {
  .game { grid-template-columns: minmax(0, 1fr); grid-template-areas: 'top' 'lights' 'stage' 'controls' 'transcript'; }
  .stage { grid-template-areas: 'bubble' 'host' 'card'; padding: 72px 40px 24px; }
  .lines { max-height: 360px; }
}
</style>
