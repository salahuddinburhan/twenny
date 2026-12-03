<script setup lang="ts">
/**
 * Talking to Elder Hoot: a cosy dialogue box over the map. One conversation = one round of
 * Twenty Questions, using the same API and rules as the Classic Show.
 */
import type { GameView } from '~/utils/types'

const props = defineProps<{ game: GameView | null; busy: boolean; intro: string }>()
const emit = defineEmits<{ send: ['ask' | 'guess', string]; hint: []; leave: [] }>()

const sfx = useSfx()
const mode = ref<'ask' | 'guess'>('ask')
const text = ref('')
const input = ref<{ inputRef?: HTMLInputElement } | null>(null)
const log = ref<HTMLElement | null>(null)

/** The engine's short replies, said the elder's way. */
function elderSays(line: string): string {
  switch (moodFromHostLine(line)) {
    case 'yes': return 'Hoo! Yes, it is!'
    case 'no': return 'Hoo-hoo... no, it is not.'
    case 'sometimes': return 'Sometimes! It depends, hoo.'
    case 'unsure': return "Hmm... I'm not sure about that one."
    default: return line
  }
}

const lines = computed(() => {
  const out: { who: 'elder' | 'you'; text: string }[] = []
  if (props.game) {
    out.push({ who: 'elder', text: `${props.intro} I'm thinking of something from the “${props.game.category}” family.` })
    for (const l of props.game.history) out.push({ who: l.who === 'you' ? 'you' : 'elder', text: l.who === 'you' ? l.text : elderSays(l.text) })
  } else {
    out.push({ who: 'elder', text: props.intro })
  }
  return out
})

// Typewriter for the newest elder line, with the elder's babble voice.
const typed = ref('')
let typer: ReturnType<typeof setInterval> | null = null
const latestElder = computed(() => [...lines.value].reverse().find((l) => l.who === 'elder')?.text ?? '')
watch(latestElder, (full) => {
  if (typer) clearInterval(typer)
  typed.value = ''
  let i = 0
  typer = setInterval(() => {
    i++
    typed.value = full.slice(0, i)
    if (i % 2) sfx.babble(full[i - 1] ?? '', 480)
    if (i >= full.length && typer) clearInterval(typer)
  }, 22)
}, { immediate: true })
onBeforeUnmount(() => typer && clearInterval(typer))
function skipTyping() {
  if (typer) clearInterval(typer)
  typed.value = latestElder.value
}

const history = computed(() => lines.value.slice(0, -1).slice(-8)) // older lines, small
const playing = computed(() => props.game?.status === 'playing' || !props.game)
const length = computed(() => text.value.trim().length)

watch(() => lines.value.length, async () => {
  await nextTick()
  if (log.value) log.value.scrollTop = log.value.scrollHeight
})

function submit() {
  if (props.busy || length.value < 2 || length.value > 200) return
  emit('send', mode.value, text.value.trim())
  text.value = ''
}

function onKey(e: KeyboardEvent) {
  if (e.key === 'Escape') {
    e.preventDefault()
    emit('leave')
  }
}

onMounted(() => nextTick(() => input.value?.inputRef?.focus()))
watch(() => props.busy, (b) => { if (!b) nextTick(() => input.value?.inputRef?.focus()) })
</script>

<template>
  <section class="chat" aria-label="Conversation with Elder Hoot" @keydown="onKey">
    <div ref="log" class="log" aria-live="polite">
      <p v-for="(l, i) in history" :key="i" class="old" :class="l.who">
        <b>{{ l.who === 'you' ? 'You' : 'Hoot' }}:</b> {{ l.text }}
      </p>
    </div>

    <div class="box" @click="skipTyping">
      <span class="name">Elder Hoot</span>
      <p class="say">{{ typed }}<span v-if="typed.length < latestElder.length" class="caret">▌</span></p>
      <span v-if="game" class="turns">{{ game.used }}/{{ game.max }}</span>
    </div>

    <form v-if="playing" class="ask" @submit.prevent="submit">
      <div class="seg" role="tablist" aria-label="Ask or guess">
        <button type="button" role="tab" :aria-selected="mode === 'ask'" :class="{ on: mode === 'ask' }" @click="mode = 'ask'">Ask</button>
        <button type="button" role="tab" :aria-selected="mode === 'guess'" :class="{ on: mode === 'guess' }" @click="mode = 'guess'">Guess</button>
      </div>
      <UInput
        ref="input"
        v-model="text"
        :placeholder="mode === 'ask' ? 'Ask a yes/no question…' : 'What is it?'"
        :aria-label="mode === 'ask' ? 'Your question' : 'Your guess'"
        maxlength="200"
        class="flex-1 min-w-40"
        :disabled="busy"
      />
      <UButton type="submit" :loading="busy" :disabled="length < 2" color="secondary" :label="mode === 'ask' ? 'Ask' : 'Guess'" />
      <UButton
        type="button"
        color="warning"
        variant="soft"
        icon="i-lucide-lightbulb"
        :disabled="!game?.hint_ready || busy"
        :aria-label="game?.hint_ready ? 'Use your one hint (counts as a turn)' : 'Hint unlocks after 10 turns'"
        label="Hint"
        @click="emit('hint')"
      />
    </form>

    <p class="keys">
      <kbd>Enter</kbd> send · <kbd>Esc</kbd> or <kbd>Z</kbd> (outside the box) leave · hint after 10 turns
      <button type="button" class="leave" @click="emit('leave')">Leave</button>
    </p>
  </section>
</template>

<style scoped>
.chat {
  display: grid;
  gap: 8px;
  padding: 12px;
  border-radius: 20px;
  background: rgba(255, 248, 232, 0.96);
  border: 4px solid #8a5a34;
  box-shadow: 0 6px 0 rgba(43, 27, 23, 0.6);
  color: #2b1b17;
}
.log { max-height: 96px; overflow-y: auto; display: grid; gap: 2px; font-size: 0.8rem; }
.old { opacity: 0.75; }
.old.you b { color: #217f74; }
.old.elder b { color: #8a5a34; }
.box {
  position: relative;
  padding: 18px 16px 12px;
  border-radius: 16px;
  background: #fff;
  border: 3px solid #e2c58e;
  min-height: 72px;
  cursor: pointer;
}
.name {
  position: absolute;
  top: -14px;
  left: 14px;
  padding: 2px 12px;
  border-radius: 999px;
  background: #f2b134;
  border: 2px solid #8a5a34;
  font-family: var(--font-display);
  font-size: 0.9rem;
}
.say { font-size: 1.05rem; font-weight: 700; line-height: 1.4; }
.caret { animation: blink 0.8s steps(2) infinite; color: #8a5a34; }
@keyframes blink { 50% { opacity: 0; } }
.turns {
  position: absolute;
  top: -12px;
  right: 14px;
  padding: 1px 10px;
  border-radius: 999px;
  background: #2a9d8f;
  color: #fff;
  font-family: var(--font-score);
  font-size: 0.8rem;
}
.ask { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.seg { display: inline-flex; border: 2px solid #8a5a34; border-radius: 999px; overflow: hidden; }
.seg button { padding: 4px 12px; font-weight: 800; font-size: 0.85rem; }
.seg button.on { background: #8a5a34; color: #fff8e8; }
.keys { font-size: 0.72rem; opacity: 0.75; display: flex; flex-wrap: wrap; gap: 4px; align-items: center; }
kbd { background: #f4e1c1; border: 1px solid #c9a77a; border-radius: 4px; padding: 0 4px; font-family: inherit; }
.leave { margin-left: auto; font-weight: 800; text-decoration: underline; }
@media (prefers-reduced-motion: reduce) { .caret { animation: none; } }
</style>
