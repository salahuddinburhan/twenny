<script setup lang="ts">
import type { VillageProgress } from '~/utils/types'
import { LEVELS } from '~/utils/levels'

useHead({ title: 'Village Adventure' })

const api = useApi()
const { data: progress, error, refresh } = await useAsyncData('village', () => api<VillageProgress>('/api/games/village'))

const unlocked = computed(() => progress.value?.unlocked ?? 1)
const done = (n: number) => !!progress.value && (progress.value.completed || n < unlocked.value)
const ICONS: Record<string, string> = {
  spring: 'i-lucide-flower-2', summer: 'i-lucide-sun', autumn: 'i-lucide-leaf', winter: 'i-lucide-snowflake', night: 'i-lucide-moon-star',
}
</script>

<template>
  <div class="mx-auto max-w-4xl space-y-8">
    <div class="text-center space-y-2">
      <p class="font-display text-lg tracking-[0.3em] text-retro-mustard">★ VERSION 2 ★</p>
      <h1 class="retro-title text-4xl sm:text-5xl">Village Adventure</h1>
      <p class="opacity-90 max-w-xl mx-auto">
        Stroll through ten cosy maps. Find <b>Elder Hoot</b> the owl on each one and guess his secret in
        20 questions to unlock the next map. Win all ten for a starry surprise!
      </p>
    </div>

    <UAlert
      v-if="error"
      color="error"
      variant="subtle"
      title="Couldn't load your village."
      :description="errorMessage(error)"
      :actions="[{ label: 'Try again', color: 'error', variant: 'solid', onClick: () => refresh() }]"
    />

    <section v-else class="maps" aria-label="Maps">
      <component
        :is="n.n <= unlocked ? 'NuxtLink' : 'div'"
        v-for="n in LEVELS"
        :key="n.n"
        :to="n.n <= unlocked ? `/village/${n.n}` : undefined"
        class="map-card"
        :class="{ locked: n.n > unlocked, done: done(n.n), current: n.n === unlocked && !progress?.completed }"
        :style="{ '--g1': n.grass[0], '--g2': n.grass[1], '--acc': n.accent }"
        :aria-label="n.n > unlocked ? `Map ${n.n}, locked` : `Map ${n.n}: ${n.name}${done(n.n) ? ', cleared' : ''}`"
      >
        <span class="num score-digits">{{ n.n }}</span>
        <UIcon :name="n.n > unlocked ? 'i-lucide-lock' : ICONS[n.season]!" class="size-7 icon" />
        <span class="name">{{ n.n > unlocked ? '???' : n.name }}</span>
        <span v-if="done(n.n)" class="badge"><UIcon name="i-lucide-check" /> Cleared</span>
        <span v-else-if="progress?.active?.[n.n]" class="badge talk">In progress</span>
        <span v-else-if="n.n === unlocked" class="badge new">Up next</span>
      </component>
    </section>

    <section class="retro-panel-dark p-5 text-sm space-y-2">
      <p class="font-display text-retro-mustard text-lg">How to play</p>
      <ul class="grid sm:grid-cols-2 gap-x-6 gap-y-1">
        <li><kbd>←↑↓→</kbd> or <kbd>W A S D</kbd> walk</li>
        <li><kbd>X</kbd> talk to Elder Hoot (stand next to him)</li>
        <li><kbd>Z</kbd> or <kbd>Esc</kbd> leave the conversation</li>
        <li><kbd>F</kbd> full screen</li>
      </ul>
      <p class="opacity-80">Same rules as the Classic Show: 20 questions, one hint after 10 turns. Wins add to your leaderboard score.</p>
    </section>
  </div>
</template>

<style scoped>
.maps { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 14px; }
.map-card {
  position: relative;
  display: grid;
  justify-items: center;
  align-content: center;
  gap: 6px;
  min-height: 140px;
  padding: 14px 10px;
  border-radius: 20px;
  text-align: center;
  color: #2b1b17;
  background: repeating-linear-gradient(45deg, var(--g1) 0 12px, var(--g2) 12px 24px);
  border: 4px solid #8a5a34;
  box-shadow: 0 5px 0 #2b1b17;
  transition: transform 0.15s;
}
a.map-card:hover, a.map-card:focus-visible { transform: translateY(-4px) rotate(-1deg); }
.map-card.locked { filter: grayscale(0.85) brightness(0.6); cursor: not-allowed; }
.map-card.current { outline: 4px dashed var(--color-retro-mustard); outline-offset: 4px; }
.num {
  position: absolute; top: 8px; left: 10px; width: 30px; height: 30px; display: grid; place-items: center;
  border-radius: 999px; background: #fff8e8; border: 2px solid #8a5a34; font-size: 0.9rem;
}
.icon { color: #2b1b17; }
.name { font-family: var(--font-display); font-size: 1.05rem; background: rgba(255, 248, 232, 0.85); padding: 0 8px; border-radius: 8px; }
.badge { font-size: 0.7rem; font-weight: 800; padding: 1px 8px; border-radius: 999px; background: #217f74; color: #fff; display: inline-flex; gap: 2px; align-items: center; }
.badge.new { background: var(--color-retro-orange); }
.badge.talk { background: #8a4fd1; }
kbd { background: rgba(244, 225, 193, 0.15); border: 1px solid rgba(244, 225, 193, 0.4); border-radius: 4px; padding: 0 5px; font-family: inherit; }
</style>
