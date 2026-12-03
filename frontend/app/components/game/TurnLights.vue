<script setup lang="ts">
/** The marquee: one bulb per turn. Bulbs chase on a win and switch off one by one on a loss. */
const props = defineProps<{ used: number; max: number; state?: 'playing' | 'won' | 'lost' }>()
const bulbs = computed(() => Array.from({ length: props.max }, (_, i) => i < props.used))
</script>

<template>
  <div class="marquee" :class="state" role="meter" :aria-valuenow="used" :aria-valuemin="0" :aria-valuemax="max" :aria-label="`${used} of ${max} turns used`">
    <span v-for="(on, i) in bulbs" :key="i" class="bulb" :class="{ on }" :style="{ '--i': i }" />
  </div>
</template>

<style scoped>
.marquee {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px;
  background: var(--color-retro-rust);
  border: 4px solid var(--color-retro-mustard);
  border-radius: 999px;
  padding: 12px 20px;
  box-shadow: inset 0 0 0 4px #7a2a0a, 0 6px 0 var(--color-retro-ink);
}
.bulb {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: #5a2a18;
  box-shadow: inset 0 -3px 0 rgba(0, 0, 0, 0.35);
  transition: background 0.3s, box-shadow 0.3s;
}
.bulb.on {
  background: radial-gradient(circle at 35% 35%, #fff6c8, var(--color-retro-mustard) 60%);
  box-shadow: 0 0 12px var(--color-retro-mustard), 0 0 24px rgba(242, 177, 52, 0.55);
}
.won .bulb { animation: chase 0.8s steps(1) infinite; animation-delay: calc(var(--i) * 0.08s); }
.lost .bulb.on { animation: off 0.25s forwards; animation-delay: calc((19 - var(--i)) * 0.06s); }

@keyframes chase {
  0%, 49% { background: radial-gradient(circle at 35% 35%, #fff, var(--color-retro-mustard) 60%); box-shadow: 0 0 18px var(--color-retro-mustard); }
  50%, 100% { background: #5a2a18; box-shadow: none; }
}
@keyframes off { to { background: #5a2a18; box-shadow: inset 0 -3px 0 rgba(0, 0, 0, 0.35); } }

@media (max-width: 640px) {
  .marquee { gap: 6px; padding: 10px 14px; border-radius: 22px; }
  .bulb { width: 18px; height: 18px; }
}
</style>
