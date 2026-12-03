<script setup lang="ts">
defineProps<{ title: string; description?: string }>()
</script>

<template>
  <div class="mx-auto w-full max-w-md">
    <section class="retro-panel">
      <header class="retro-panel-head">
        <h1 class="text-2xl">{{ title }}</h1>
      </header>
      <div class="p-6 space-y-4">
        <p v-if="description" class="text-muted">{{ description }}</p>
        <slot />
      </div>
      <footer v-if="$slots.footer" class="border-t-2 border-dashed border-(--ui-border-accented) px-6 py-4 text-sm text-muted space-y-1">
        <slot name="footer" />
      </footer>
    </section>
  </div>
</template>

<style scoped>
:slotted(a) { color: var(--color-tangerine-700); font-weight: 800; }
:slotted(p a), footer :deep(a) { color: var(--color-tangerine-700); font-weight: 800; }
</style>
