<script setup lang="ts">
/** Shown instead of a page when the API can't be reached (Postgres or the API server is down). */
const { user, offline, refresh } = useAuth()
const route = useRoute()
const retrying = ref(false)

useHead({ title: 'Off the air' })

async function retry() {
  retrying.value = true
  try {
    await refresh()
    if (!offline.value && !user.value) {
      await navigateTo({ path: '/login', query: route.fullPath === '/' ? {} : { redirect: route.fullPath } })
    }
  } finally {
    retrying.value = false
  }
}
</script>

<template>
  <section class="mx-auto max-w-lg retro-panel overflow-hidden text-center" role="alert">
    <header class="retro-panel-head"><h1 class="text-xl">We'll be right back!</h1></header>
    <div class="p-8 space-y-4">
      <div class="test-card" aria-hidden="true">
        <span v-for="c in 6" :key="c" />
      </div>
      <p class="font-extrabold text-lg">Can't reach the game server.</p>
      <p class="text-sm text-muted">
        The show is off the air for a moment. Check that the API and the database are running, then try again.
      </p>
      <UButton size="lg" class="btn-3d" icon="i-lucide-refresh-cw" :loading="retrying" label="Try again" @click="retry" />
    </div>
  </section>
</template>

<style scoped>
/* little TV test-card colour bars */
.test-card {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  height: 64px;
  max-width: 260px;
  margin: 0 auto;
  border: 4px solid var(--color-retro-bg);
  border-radius: 12px;
  overflow: hidden;
}
.test-card span:nth-child(1) { background: var(--color-retro-cream); }
.test-card span:nth-child(2) { background: var(--color-retro-mustard); }
.test-card span:nth-child(3) { background: var(--color-retro-orange); }
.test-card span:nth-child(4) { background: var(--color-retro-teal); }
.test-card span:nth-child(5) { background: var(--color-retro-rust); }
.test-card span:nth-child(6) { background: var(--color-retro-bg); }
</style>
