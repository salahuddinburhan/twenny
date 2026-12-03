<script setup lang="ts">
const { user, offline, logout } = useAuth()
const route = useRoute()
const sfx = useSfx()
const isActive = (to: string) => (to === '/' ? route.path === '/' : route.path.startsWith(to))
const serverDown = computed(() => offline.value && !user.value && !PUBLIC_PATHS.includes(route.path))

const links = [
  { to: '/', label: 'Lobby', icon: 'i-lucide-house' },
  { to: '/village', label: 'Village', icon: 'i-lucide-trees' },
  { to: '/leaderboard', label: 'Leaderboard', icon: 'i-lucide-trophy' },
  { to: '/stats', label: 'Stats', icon: 'i-lucide-chart-no-axes-column' },
  { to: '/settings', label: 'Settings', icon: 'i-lucide-settings' },
]
</script>

<template>
  <div class="min-h-screen flex flex-col text-retro-cream">
    <header class="site-header">
      <UContainer class="flex flex-wrap items-center justify-center sm:justify-between gap-x-4 gap-y-2 py-3">
        <NuxtLink to="/" class="retro-title brand text-xl sm:text-3xl whitespace-nowrap" aria-label="Twenny, go to the lobby">
          Twenny!
        </NuxtLink>
        <nav v-if="user" class="flex flex-wrap items-center justify-center gap-1" aria-label="Main">
          <UButton
            v-for="link in links"
            :key="link.to"
            :to="link.to"
            :icon="link.icon"
            :label="link.label"
            :variant="isActive(link.to) ? 'solid' : 'ghost'"
            :color="isActive(link.to) ? 'warning' : 'neutral'"
            class="nav-btn"
            :class="{ active: isActive(link.to) }"
          />
          <UTooltip :text="sfx.enabled.value ? 'Sound on (click to mute)' : 'Sound off (click to unmute)'">
            <UButton
              variant="ghost"
              color="neutral"
              :icon="sfx.enabled.value ? 'i-lucide-volume-2' : 'i-lucide-volume-x'"
              :aria-label="sfx.enabled.value ? 'Mute sound effects' : 'Turn sound effects on'"
              :aria-pressed="sfx.enabled.value"
              class="nav-btn"
              @click="sfx.toggle()"
            />
          </UTooltip>
          <UButton variant="ghost" color="neutral" icon="i-lucide-log-out" label="Log out" class="nav-btn" @click="logout" />
        </nav>
      </UContainer>
    </header>
    <main class="flex-1 py-6 sm:py-10">
      <UContainer>
        <SetupDialog />
        <ServerDown v-if="serverDown" />
        <slot v-else />
      </UContainer>
    </main>
  </div>
</template>

<style scoped>
.site-header {
  background: rgba(18, 12, 10, 0.55);
  border-bottom: 4px solid var(--color-retro-mustard);
  box-shadow: 0 4px 0 var(--color-retro-rust);
}
.brand { text-shadow: 2px 2px 0 var(--color-retro-rust), 4px 4px 0 var(--color-retro-teal); }
@media (min-width: 640px) { .brand { text-shadow: 3px 3px 0 var(--color-retro-rust), 6px 6px 0 var(--color-retro-teal); } }
.nav-btn:not(.active) { color: var(--color-retro-cream); }
.nav-btn:not(.active):hover { background: rgba(244, 225, 193, 0.12); }
@media (max-width: 640px) {
  .nav-btn :deep(span:not([class*='i-'])) { display: none; }
}
</style>
