<script setup lang="ts">
import type { NuxtError } from '#app'

const props = defineProps<{ error: NuxtError }>()
const notFound = computed(() => props.error.statusCode === 404)

useHead({ title: `${notFound.value ? 'Page not found' : 'Error'} · Twenny` })

const goHome = () => clearError({ redirect: '/' })
</script>

<template>
  <UApp>
    <NuxtLayout>
      <section class="mx-auto max-w-lg retro-panel overflow-hidden text-center">
        <header class="retro-panel-head">
          <h1 class="text-xl">{{ notFound ? 'Wrong channel!' : 'Technical difficulties' }}</h1>
        </header>
        <div class="p-8 space-y-4">
          <p class="score-digits text-6xl text-retro-rust">{{ error.statusCode || 500 }}</p>
          <p class="font-extrabold text-lg">
            {{ notFound ? "There's no show on this page." : 'Something went wrong backstage.' }}
          </p>
          <p class="text-sm text-muted">
            {{ notFound ? 'The page you asked for does not exist.' : 'Please go back to the lobby and try again.' }}
          </p>
          <UButton size="lg" class="btn-3d" icon="i-lucide-house" label="Back to the lobby" @click="goHome" />
        </div>
      </section>
    </NuxtLayout>
  </UApp>
</template>
