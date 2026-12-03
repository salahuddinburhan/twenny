<script setup lang="ts">
import type { Stats } from '~/utils/types'

useHead({ title: 'Stats' })

const api = useApi()
const { data: stats, status, error, refresh } = await useAsyncData('stats', () => api<Stats>('/api/stats/me'))

const pct = (x: number) => `${Math.round(x * 100)}%`

const tiles = computed(() => {
  const s = stats.value
  if (!s) return []
  return [
    { label: 'Total score', value: s.total_score.toLocaleString(), icon: 'i-lucide-star', hero: true },
    { label: 'Games played', value: s.games_played.toLocaleString(), icon: 'i-lucide-gamepad-2' },
    { label: 'Win rate', value: s.games_played ? pct(s.win_rate) : '—', sub: `${s.wins} won · ${s.losses} lost`, icon: 'i-lucide-target' },
    { label: 'Best score', value: s.best_score?.toLocaleString() ?? '—', icon: 'i-lucide-trophy' },
    { label: 'Avg turns per win', value: s.avg_turns_per_win != null ? s.avg_turns_per_win.toFixed(1) : '—', sub: 'Fewer is better', icon: 'i-lucide-timer' },
    { label: 'Win streak', value: String(s.current_win_streak), sub: `Best: ${s.best_win_streak}`, icon: 'i-lucide-flame' },
    { label: 'Hint usage', value: s.games_played ? pct(s.hint_usage_rate) : '—', sub: 'Of finished games', icon: 'i-lucide-lightbulb' },
  ]
})

/** Oldest on the left so the strip reads like a timeline; newest gets the "latest" marker. */
const strip = computed(() => [...(stats.value?.last_10 ?? [])].reverse())

/** Meter list: one row per category, wins against games played; ranked by wins, then played. */
const categories = computed(() =>
  [...(stats.value?.wins_by_category ?? [])].sort(
    (a, b) => b.wins - a.wins || b.played - a.played || a.category.localeCompare(b.category),
  ),
)
const maxPlayed = computed(() => Math.max(1, ...categories.value.map((c) => c.played)))

const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1)
const when = (iso: string) =>
  new Date(iso).toLocaleString('en-GB', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
</script>

<template>
  <div class="mx-auto max-w-4xl space-y-8">
    <div class="text-center space-y-2">
      <p class="font-display text-lg tracking-[0.3em] text-retro-mustard">★ YOUR SCORECARD ★</p>
      <h1 class="retro-title text-4xl sm:text-5xl">Stats</h1>
    </div>

    <UAlert
      v-if="error"
      color="error"
      variant="subtle"
      icon="i-lucide-tv-minimal"
      title="Couldn't load your stats."
      :description="errorMessage(error)"
      :actions="[{ label: 'Try again', color: 'error', variant: 'solid', onClick: () => refresh() }]"
    />

    <div v-else-if="status === 'pending' && !stats" class="grid gap-4 grid-cols-2 sm:grid-cols-4">
      <USkeleton v-for="i in 8" :key="i" class="h-28 rounded-2xl" />
    </div>

    <section v-else-if="stats && !stats.games_played" class="retro-panel overflow-hidden text-center">
      <header class="retro-panel-head"><h2 class="text-xl">No games yet</h2></header>
      <div class="p-8 space-y-4">
        <UIcon name="i-lucide-chart-no-axes-column" class="size-12 text-retro-rust" />
        <p class="font-bold">Finish your first game and your scorecard will appear here.</p>
        <UButton to="/" size="lg" class="btn-3d" icon="i-lucide-play" label="Go to the lobby" />
      </div>
    </section>

    <template v-else-if="stats">
      <!-- KPI tiles -->
      <section class="grid gap-4 grid-cols-2 sm:grid-cols-4" aria-label="Summary">
        <div v-for="t in tiles" :key="t.label" class="tile" :class="{ 'col-span-2': t.hero }">
          <div class="flex items-center justify-between gap-2">
            <span class="text-[11px] font-extrabold tracking-widest uppercase">{{ t.label }}</span>
            <UIcon :name="t.icon" class="size-5 shrink-0 text-retro-mustard" />
          </div>
          <span class="score-digits text-3xl text-retro-orange">{{ t.value }}</span>
          <span v-if="t.sub" class="text-xs opacity-80">{{ t.sub }}</span>
        </div>
      </section>

      <!-- last 10 -->
      <section class="retro-panel overflow-hidden">
        <header class="retro-panel-head flex items-center justify-between gap-2">
          <h2 class="text-xl">{{ strip.length === 1 ? 'Last game' : `Last ${strip.length} games` }}</h2>
          <span class="text-xs tracking-widest">OLDEST → LATEST</span>
        </header>
        <ol class="p-5 flex flex-wrap gap-2.5" aria-label="Recent results, oldest first">
          <li v-for="(g, i) in strip" :key="g.game_id">
            <UTooltip :delay-duration="0">
              <NuxtLink
                :to="`/play/${g.game_id}`"
                class="result-chip"
                :class="[g.status, { latest: i === strip.length - 1 }]"
                :aria-label="`${g.status === 'won' ? 'Won' : 'Lost'}: ${g.answer}, ${g.used} turns, ${g.score} points`"
              >
                <UIcon :name="g.status === 'won' ? 'i-lucide-check' : 'i-lucide-x'" class="size-4" />
                <span class="score-digits">{{ g.status === 'won' ? 'W' : 'L' }}</span>
              </NuxtLink>
              <template #content>
                <div class="p-1 text-xs space-y-0.5">
                  <p class="font-extrabold">{{ g.status === 'won' ? 'Won' : 'Lost' }} · {{ g.answer }}</p>
                  <p>{{ cap(g.category) }} · {{ g.used }} turns{{ g.hinted ? ' · hint used' : '' }}</p>
                  <p>{{ g.score }} points · {{ when(g.finished_at) }}</p>
                </div>
              </template>
            </UTooltip>
          </li>
        </ol>
        <p class="px-5 pb-4 -mt-2 text-xs text-muted">Hover or focus a game for details. Select it to see the full transcript.</p>
      </section>

      <!-- wins by category: meter list -->
      <section class="retro-panel overflow-hidden">
        <header class="retro-panel-head"><h2 class="text-xl">Wins by category</h2></header>
        <div class="p-5 sm:p-6">
          <p class="text-sm text-muted mb-4">Filled bar = wins. Light bar = games played. Bars share one scale.</p>
          <ul class="space-y-3">
            <li v-for="c in categories" :key="c.category" class="meter-row">
              <span class="font-extrabold">{{ cap(c.category) }}</span>
              <UTooltip :delay-duration="0" :text="`${cap(c.category)}: ${c.wins} won of ${c.played} played${c.played ? ` (${pct(c.wins / c.played)})` : ''}`">
                <div
                  class="meter"
                  tabindex="0"
                  role="img"
                  :aria-label="`${cap(c.category)}: ${c.wins} won of ${c.played} played`"
                >
                  <div class="meter-played" :style="{ width: `${(c.played / maxPlayed) * 100}%` }">
                    <div class="meter-wins" :style="{ width: c.played ? `${(c.wins / c.played) * 100}%` : '0%' }" />
                  </div>
                </div>
              </UTooltip>
              <span class="text-sm font-bold tabular-nums text-right whitespace-nowrap">
                {{ c.wins }} / {{ c.played }}
              </span>
            </li>
          </ul>
        </div>
      </section>
    </template>
  </div>
</template>

<style scoped>
.tile {
  display: grid;
  gap: 6px;
  align-content: start;
  padding: 14px 16px;
  border-radius: 16px;
  background: var(--color-retro-panel);
  color: var(--color-retro-cream);
  border: 3px solid var(--color-retro-mustard);
  box-shadow: 4px 4px 0 var(--color-retro-ink);
  min-width: 0;
}

.result-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 8px 12px;
  border-radius: 999px;
  border: 3px solid var(--color-retro-bg);
  font-size: 1rem;
  box-shadow: 0 3px 0 var(--color-retro-bg);
  transition: transform 0.12s;
}
.result-chip:hover, .result-chip:focus-visible { transform: translateY(-2px); }
.result-chip.won { background: #217f74; color: #fff; }
.result-chip.lost { background: var(--color-retro-rust); color: #fff; }
.result-chip.latest { outline: 3px dashed var(--color-retro-orange); outline-offset: 3px; }

.meter-row {
  display: grid;
  grid-template-columns: 6.5rem minmax(0, 1fr) 3.5rem;
  align-items: center;
  gap: 12px;
}
.meter { height: 20px; display: flex; align-items: center; border-radius: 4px; }
.meter:focus-visible { outline: 3px solid var(--color-retro-orange); outline-offset: 3px; }
.meter-played {
  height: 100%;
  min-width: 2px;
  background: #cdebe7; /* lagoon-100: lighter step of the same ramp */
  border-radius: 0 4px 4px 0;
  overflow: hidden;
}
.meter-wins { height: 100%; background: #217f74; /* lagoon-600 */ border-radius: 0 4px 4px 0; }

@media (max-width: 480px) {
  .meter-row { grid-template-columns: minmax(0, 1fr) auto; }
  .meter-row > :nth-child(2) { grid-column: 1 / -1; grid-row: 2; }
}
</style>
