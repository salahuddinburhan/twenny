<script setup lang="ts">
import type { GameView, Stats, VillageProgress } from '~/utils/types'

useHead({ title: 'Lobby' })

const { user } = useAuth()
const api = useApi()
const toast = useToast()
const sfx = useSfx()

const { data: stats, error: statsError, refresh: refreshStats } = await useAsyncData('lobby:stats', () => api<Stats>('/api/stats/me'))
const { data: village } = await useAsyncData('lobby:village', () =>
  api<VillageProgress>('/api/games/village').catch(() => null),
)
const { data: active } = await useAsyncData('lobby:active', () =>
  api<GameView>('/api/games/active').catch(() => null),
)

const starting = ref(false)

async function startGame() {
  sfx.play('start')
  starting.value = true
  try {
    const game = await api<GameView>('/api/games', { method: 'POST' })
    await navigateTo(`/play/${game.id}`)
  } catch (e) {
    toast.add({ title: errorMessage(e), color: 'error' })
  } finally {
    starting.value = false
  }
}

async function copyId() {
  if (!user.value) return
  try {
    await navigator.clipboard.writeText(user.value.in_game_id)
    toast.add({ title: 'In-game ID copied', description: user.value.in_game_id, icon: 'i-lucide-copy-check', color: 'success' })
  } catch {
    toast.add({ title: "Couldn't copy. Select the ID and copy it yourself.", color: 'warning' })
  }
}
</script>

<template>
  <div class="mx-auto max-w-3xl space-y-8">
    <p class="text-center font-display text-lg tracking-[0.3em] text-retro-mustard">★ TONIGHT'S CONTESTANT ★</p>

    <!-- name tag -->
    <section v-if="user" class="retro-panel overflow-hidden">
      <header class="retro-panel-head flex items-center justify-between gap-3">
        <span class="text-sm tracking-[0.25em]">HELLO, MY NAME IS</span>
        <UIcon name="i-lucide-mic-vocal" class="size-6" />
      </header>
      <div class="p-6 sm:p-8 grid gap-6 sm:grid-cols-[1fr_auto] items-center">
        <div class="space-y-3 min-w-0">
          <h1 class="font-display text-4xl sm:text-5xl text-retro-bg break-words">{{ user.username }}</h1>
          <div class="flex flex-wrap items-center gap-2">
            <span class="text-xs font-extrabold tracking-widest text-muted">IN-GAME ID</span>
            <span class="id-chip score-digits">{{ user.in_game_id }}</span>
            <UButton
              icon="i-lucide-copy"
              size="sm"
              color="neutral"
              variant="soft"
              label="Copy"
              aria-label="Copy in-game ID"
              @click="copyId"
            />
          </div>
        </div>
        <div class="score-box">
          <span class="text-xs font-extrabold tracking-widest">TOTAL SCORE</span>
          <NumberTicker class="score-digits text-4xl" :value="stats?.total_score ?? 0" />
          <span class="text-xs">{{ stats?.wins ?? 0 }} wins · {{ stats?.games_played ?? 0 }} games</span>
        </div>
      </div>
    </section>

    <UAlert
      v-if="statsError"
      color="warning"
      variant="subtle"
      icon="i-lucide-tv-minimal"
      title="Couldn't load your score just now."
      :description="errorMessage(statsError)"
      :actions="[{ label: 'Try again', color: 'warning', variant: 'solid', onClick: () => refreshStats() }]"
    />

    <!-- pick a mode -->
    <section class="grid gap-5 sm:grid-cols-2" aria-label="Game modes">
      <div class="mode-card classic">
        <p class="mode-kicker">VERSION 1</p>
        <h2 class="mode-title"><UIcon name="i-lucide-tv" class="size-7" /> Classic Show</h2>
        <p class="text-sm">The '70s TV quiz: the host thinks of something, you get 20 questions.</p>
        <div class="flex flex-col gap-3">
          <UButton
            size="xl"
            class="btn-3d text-lg justify-center"
            icon="i-lucide-play"
            :loading="starting"
            label="Start new game"
            @click="startGame"
          />
          <UButton
            v-if="active"
            size="lg"
            color="secondary"
            class="btn-3d justify-center"
            icon="i-lucide-rotate-ccw"
            :to="`/play/${active.id}`"
            :label="`Resume game · ${active.used}/${active.max}`"
          />
        </div>
      </div>
      <div class="mode-card village">
        <p class="mode-kicker">VERSION 2 · NEW!</p>
        <h2 class="mode-title"><UIcon name="i-lucide-trees" class="size-7" /> Village Adventure</h2>
        <p class="text-sm">Stroll ten cosy maps and out-guess Elder Hoot the owl to unlock the next one.</p>
        <div class="flex flex-col gap-3">
          <UButton
            size="xl"
            color="secondary"
            class="btn-3d text-lg justify-center"
            icon="i-lucide-footprints"
            :to="village?.completed ? '/village' : `/village/${village?.unlocked ?? 1}`"
            :label="village?.completed ? 'All maps cleared! Revisit' : `Enter map ${village?.unlocked ?? 1} of 10`"
          />
          <UButton size="lg" color="neutral" variant="soft" class="justify-center" icon="i-lucide-map" to="/village" label="See all maps" />
        </div>
      </div>
    </section>

    <section class="flex flex-wrap gap-3 justify-center">
      <UButton to="/leaderboard" size="lg" color="warning" variant="soft" class="lobby-link" icon="i-lucide-trophy" label="Leaderboard" />
      <UButton to="/stats" size="lg" color="warning" variant="soft" class="lobby-link" icon="i-lucide-chart-no-axes-column" label="My stats" />
    </section>

    <p class="text-center text-sm opacity-80">
      Ask up to 20 yes/no questions to find the secret. A hint unlocks after 10 turns.
      Win with fewer turns for a bigger score!
    </p>
  </div>
</template>

<style scoped>
.id-chip {
  background: var(--color-retro-bg);
  color: var(--color-retro-mustard);
  padding: 4px 12px;
  border-radius: 8px;
  font-size: 1.1rem;
}
.score-box {
  display: grid;
  justify-items: center;
  gap: 4px;
  padding: 14px 22px;
  border-radius: 16px;
  background: var(--color-retro-bg);
  color: var(--color-retro-orange);
  border: 4px solid var(--color-retro-mustard);
  box-shadow: 4px 4px 0 var(--color-retro-rust);
}
.mode-card {
  display: grid;
  gap: 12px;
  align-content: start;
  padding: 20px;
  border-radius: 22px;
  border: 5px solid var(--color-retro-mustard);
  box-shadow: 6px 6px 0 var(--color-retro-ink);
}
.mode-card.classic { background: var(--color-retro-panel); }
.mode-card.village {
  background: repeating-linear-gradient(45deg, #2f5d43 0 14px, #2a5340 14px 28px);
  border-color: #8fd16a;
}
.mode-kicker { font-size: 0.7rem; font-weight: 800; letter-spacing: 0.25em; color: var(--color-retro-mustard); }
.mode-title { font-family: var(--font-display); font-size: 1.7rem; display: flex; gap: 8px; align-items: center; }
.lobby-link { border: 2px solid var(--color-retro-mustard); color: var(--color-retro-mustard); background: rgba(18, 12, 10, 0.4); }
.lobby-link:hover { background: rgba(242, 177, 52, 0.15); }
.score-box span:not(.score-digits) { color: var(--color-retro-cream); }
</style>
