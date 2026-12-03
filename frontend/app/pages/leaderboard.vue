<script setup lang="ts">
import type { TabsItem } from '@nuxt/ui'
import type { Leaderboard, LeaderboardEntry, Period } from '~/utils/types'

useHead({ title: 'Leaderboard' })

const api = useApi()
const route = useRoute()
const router = useRouter()

const tabs: TabsItem[] = [
  { label: 'Daily', value: 'daily', icon: 'i-lucide-sun' },
  { label: 'Weekly', value: 'weekly', icon: 'i-lucide-calendar-days' },
  { label: 'All-time', value: 'all', icon: 'i-lucide-trophy' },
]

const PERIODS: Period[] = ['daily', 'weekly', 'all']
const initial = PERIODS.includes(route.query.period as Period) ? (route.query.period as Period) : 'daily'
const period = ref<Period>(initial)

const { data, status, error, refresh } = await useAsyncData(
  'leaderboard',
  () => api<Leaderboard>('/api/leaderboard', { query: { period: period.value, limit: 50 } }),
  { watch: [period] },
)

watch(period, (p) => router.replace({ query: { ...route.query, period: p } }))

const entries = computed(() => data.value?.entries ?? [])
const me = computed(() => data.value?.me ?? null)
const meInList = computed(() => entries.value.some((e) => e.is_me))

/** Podium shows the top three rows in the order 2nd, 1st, 3rd. */
const podium = computed(() => {
  const top = entries.value.slice(0, 3)
  return [top[1], top[0], top[2]].filter(Boolean) as LeaderboardEntry[]
})

const periodNote = computed(() => {
  if (period.value === 'daily') return 'Since midnight today (Kuala Lumpur time).'
  if (period.value === 'weekly') return 'Since Monday 00:00 (Kuala Lumpur time).'
  return 'Every finished game since the show began.'
})

/** Fixed slots: 1st in the middle, 2nd on the left, 3rd on the right (by list position, so ties stay in order). */
function podiumColumn(e: LeaderboardEntry) {
  const i = entries.value.indexOf(e)
  return i === 0 ? '2' : i === 1 ? '1' : '3'
}

function place(rank: number) {
  return rank === 1 ? 'gold' : rank === 2 ? 'silver' : rank === 3 ? 'bronze' : ''
}
</script>

<template>
  <div class="mx-auto max-w-3xl space-y-8">
    <div class="text-center space-y-2">
      <p class="font-display text-lg tracking-[0.3em] text-retro-mustard">★ HALL OF FAME ★</p>
      <h1 class="retro-title text-4xl sm:text-5xl">Leaderboard</h1>
    </div>

    <UTabs
      v-model="period"
      :items="tabs"
      :content="false"
      color="warning"
      size="lg"
      class="period-tabs"
    />
    <p class="text-center text-sm opacity-80 -mt-4">{{ periodNote }}</p>

    <UAlert
      v-if="error"
      color="error"
      variant="subtle"
      icon="i-lucide-tv-minimal"
      title="Couldn't load the leaderboard."
      :description="errorMessage(error)"
      :actions="[{ label: 'Try again', color: 'error', variant: 'solid', onClick: () => refresh() }]"
    />

    <template v-else-if="status === 'pending' && !data">
      <USkeleton class="h-48 w-full rounded-3xl" />
      <USkeleton class="h-64 w-full rounded-3xl" />
    </template>

    <!-- empty -->
    <section v-else-if="!entries.length" class="retro-panel overflow-hidden text-center">
      <header class="retro-panel-head"><h2 class="text-xl">No scores yet</h2></header>
      <div class="p-8 space-y-4">
        <UIcon name="i-lucide-mic-vocal" class="size-12 text-retro-rust" />
        <p class="font-bold">Nobody has finished a game in this period. The stage is yours!</p>
        <UButton to="/" size="lg" class="btn-3d" icon="i-lucide-play" label="Go to the lobby" />
      </div>
    </section>

    <template v-else>
      <!-- podium -->
      <section class="podium" aria-label="Top three">
        <div
          v-for="e in podium"
          :key="e.in_game_id"
          class="podium-step"
          :class="[place(e.rank), { me: e.is_me }]"
          :style="{ gridColumn: podiumColumn(e) }"
        >
          <div class="podium-who">
            <UIcon :name="e.rank === 1 ? 'i-lucide-crown' : 'i-lucide-medal'" class="size-7 podium-icon" />
            <p class="font-display text-base sm:text-xl leading-tight truncate max-w-full" :title="e.username">{{ e.username }}</p>
            <p class="text-xs opacity-80">{{ e.in_game_id }}</p>
            <UBadge v-if="e.is_me" color="warning" variant="solid" size="sm" label="YOU" class="font-extrabold" />
          </div>
          <div class="podium-block">
            <span class="podium-rank score-digits">{{ e.rank }}</span>
            <span class="score-digits text-lg sm:text-2xl">{{ e.total_score.toLocaleString() }}</span>
            <span class="text-[11px] tracking-wider opacity-90">{{ e.wins }} W · {{ e.games }} G</span>
          </div>
        </div>
      </section>

      <!-- ranked list -->
      <section class="retro-panel overflow-hidden">
        <header class="retro-panel-head flex items-center justify-between">
          <h2 class="text-xl">Rankings</h2>
          <span class="text-xs tracking-widest">{{ entries.length }} {{ entries.length === 1 ? 'PLAYER' : 'PLAYERS' }}</span>
        </header>
        <table class="board w-full">
          <caption class="sr-only">Leaderboard rankings for this period</caption>
          <thead>
            <tr>
              <th scope="col" class="w-14">#</th>
              <th scope="col" class="text-left">Contestant</th>
              <th scope="col" class="text-right">Score</th>
              <th scope="col" class="text-right hidden sm:table-cell">Wins</th>
              <th scope="col" class="text-right hidden sm:table-cell">Games</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="e in entries" :key="e.in_game_id" :class="{ me: e.is_me }" :aria-current="e.is_me ? 'true' : undefined">
              <td class="text-center">
                <span class="rank-chip score-digits" :class="place(e.rank)">{{ e.rank }}</span>
              </td>
              <td class="min-w-0">
                <span class="font-extrabold break-all">{{ e.username }}</span>
                <UBadge v-if="e.is_me" color="warning" variant="solid" size="sm" label="YOU" class="ml-2 font-extrabold" />
                <span class="block text-xs text-muted">{{ e.in_game_id }}<span class="sm:hidden"> · {{ e.wins }} W · {{ e.games }} G</span></span>
              </td>
              <td class="text-right score-digits text-lg">{{ e.total_score.toLocaleString() }}</td>
              <td class="text-right font-bold hidden sm:table-cell">{{ e.wins }}</td>
              <td class="text-right font-bold hidden sm:table-cell">{{ e.games }}</td>
            </tr>
          </tbody>
        </table>
      </section>

      <!-- my row when outside the top list -->
      <section v-if="me && !meInList" class="retro-panel-dark p-4 flex items-center justify-between gap-4">
        <div>
          <p class="text-xs font-extrabold tracking-widest text-retro-mustard">YOUR PLACE</p>
          <p class="font-display text-xl">#{{ me.rank }} · {{ me.username }}</p>
        </div>
        <div class="text-right">
          <p class="score-digits text-2xl text-retro-orange">{{ me.total_score.toLocaleString() }}</p>
          <p class="text-xs">{{ me.wins }} W · {{ me.games }} G</p>
        </div>
      </section>
    </template>

    <p v-if="!error && data && !me" class="text-center text-sm">
      You're not on this board yet. Finish a game to get ranked!
      <ULink to="/" class="font-extrabold text-retro-mustard underline">Play now</ULink>
    </p>
  </div>
</template>

<style scoped>
.period-tabs :deep([role='tablist']) {
  background: var(--color-retro-panel);
  border: 3px solid var(--color-retro-mustard);
  border-radius: 999px;
  padding: 4px;
}
.period-tabs :deep([role='tab']) { color: var(--color-retro-cream); font-weight: 800; border-radius: 999px; }
.period-tabs :deep([role='tab'][data-state='active']) { color: var(--color-retro-bg); }
.period-tabs :deep([role='tablist'] > span:first-child) { border-radius: 999px; }
@media (max-width: 420px) {
  .period-tabs :deep([role='tab'] > span[class*='i-']) { display: none; }
  .period-tabs :deep([role='tab']) { padding-inline: 6px; }
}

/* ---- podium ---- */
.podium {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  align-items: end;
  gap: 10px;
}
.podium-step { display: grid; gap: 8px; text-align: center; min-width: 0; }
.podium-who { display: grid; justify-items: center; gap: 2px; padding: 0 4px; min-width: 0; }
.podium-block {
  display: grid;
  align-content: start;
  justify-items: center;
  gap: 2px;
  padding: 10px 4px;
  border: 4px solid var(--color-retro-ink);
  border-bottom: 0;
  border-radius: 14px 14px 0 0;
  box-shadow: inset 0 -6px 0 rgba(0, 0, 0, 0.15);
  color: var(--color-retro-bg);
}
.podium-rank { font-size: 2.2rem; line-height: 1; }
.gold .podium-block { background: var(--color-retro-mustard); height: 170px; }
.silver .podium-block { background: var(--color-retro-cream); height: 130px; }
.bronze .podium-block { background: var(--color-retro-orange); height: 105px; }
.gold .podium-icon { color: var(--color-retro-mustard); }
.silver .podium-icon { color: var(--color-retro-cream); }
.bronze .podium-icon { color: var(--color-retro-orange); }
.podium-step.me .podium-block { outline: 4px dashed var(--color-retro-teal); outline-offset: 3px; }
.podium-step.gold .podium-icon { animation: bob 2.4s ease-in-out infinite; }
@keyframes bob { 50% { transform: translateY(-4px) rotate(-6deg); } }

/* ---- table ---- */
.board th {
  font-size: 0.7rem;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  padding: 10px 12px;
  color: var(--ui-text-muted);
  border-bottom: 3px solid var(--color-retro-mustard);
}
.board td { padding: 10px 12px; border-bottom: 1px solid rgba(43, 27, 23, 0.12); vertical-align: middle; }
.board tbody tr:last-child td { border-bottom: 0; }
.board tbody tr:hover { background: rgba(242, 177, 52, 0.12); }
.board tr.me { background: rgba(42, 157, 143, 0.18); }
.board tr.me td:first-child { box-shadow: inset 6px 0 0 var(--color-retro-teal); }
.rank-chip {
  display: inline-grid;
  place-items: center;
  min-width: 2.2rem;
  height: 2.2rem;
  border-radius: 999px;
  background: rgba(43, 27, 23, 0.08);
}
.rank-chip.gold { background: var(--color-retro-mustard); border: 2px solid var(--color-retro-bg); }
.rank-chip.silver { background: #e6d3b3; border: 2px solid var(--color-retro-bg); }
.rank-chip.bronze { background: var(--color-retro-orange); border: 2px solid var(--color-retro-bg); }

@media (prefers-reduced-motion: reduce) {
  .podium-step.gold .podium-icon { animation: none; }
}
</style>
