<script setup lang="ts">
/** A two-sided card that flips over (3D) when `flipped` becomes true. */
defineProps<{ flipped: boolean }>()
</script>

<template>
  <div class="flip" :class="{ flipped }">
    <div class="inner">
      <div class="face front" :aria-hidden="flipped"><slot name="front" /></div>
      <div class="face back" :aria-hidden="!flipped"><slot name="back" /></div>
    </div>
  </div>
</template>

<style scoped>
.flip { perspective: 900px; width: 240px; height: 150px; }
.inner {
  position: relative;
  width: 100%;
  height: 100%;
  transform-style: preserve-3d;
  transition: transform 0.9s cubic-bezier(0.3, 1.4, 0.5, 1);
}
.flipped .inner { transform: rotateY(180deg); }
.face {
  position: absolute;
  inset: 0;
  backface-visibility: hidden;
  display: grid;
  place-items: center;
  align-content: center;
  gap: 2px;
  text-align: center;
  border-radius: 14px;
  border: 5px solid var(--color-retro-bg);
  box-shadow: 6px 6px 0 var(--color-retro-ink);
}
.front {
  background: repeating-linear-gradient(45deg, var(--color-retro-mustard) 0 14px, #e9a521 14px 28px);
}
.back { background: var(--color-retro-cream); color: var(--color-retro-bg); transform: rotateY(180deg); }
@media (max-width: 640px) { .flip { width: 210px; height: 132px; } }
</style>
