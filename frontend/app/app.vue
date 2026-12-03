<script setup lang="ts">
const SHOW = 'Twenny'
useHead({ titleTemplate: (t) => (t && t !== SHOW ? `${t} · ${SHOW}` : SHOW) })
</script>

<template>
  <UApp>
    <NuxtLayout>
      <NuxtPage />
    </NuxtLayout>
  </UApp>
</template>
