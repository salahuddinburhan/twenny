<script setup lang="ts">
/** After map 10: a starry festival over the summit, fireworks, and a thank-you from Elder Hoot. */
import confetti from 'canvas-confetti'

defineProps<{ score: number }>()
const emit = defineEmits<{ close: [] }>()
const sfx = useSfx()

let timer: ReturnType<typeof setInterval> | null = null
onMounted(() => {
  sfx.play('unlock')
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  const colours = ['#F2B134', '#E8702A', '#2A9D8F', '#F6A5C0', '#FFF3B0']
  let shots = 0
  timer = setInterval(() => {
    confetti({
      particleCount: 60, spread: 360, startVelocity: 28, ticks: 90, gravity: 0.6, scalar: 0.9,
      origin: { x: 0.15 + Math.random() * 0.7, y: 0.15 + Math.random() * 0.35 }, colors: colours, shapes: ['star', 'circle'],
    })
    if (++shots > 14 && timer) clearInterval(timer)
  }, 600)
})
onBeforeUnmount(() => timer && clearInterval(timer))

const stars = Array.from({ length: 60 }, (_, i) => ({
  left: `${(i * 37) % 100}%`, top: `${(i * 53) % 70}%`, delay: `${(i % 10) * 0.3}s`, size: `${1 + (i % 3)}px`,
}))
</script>

<template>
  <div class="final" role="dialog" aria-modal="true" aria-labelledby="final-title">
    <span v-for="(s, i) in stars" :key="i" class="star" :style="{ left: s.left, top: s.top, animationDelay: s.delay, width: s.size, height: s.size }" />
    <div class="content">
      <p class="kicker">★ ALL TEN MAPS CLEARED ★</p>
      <h2 id="final-title">You're the Village Hero!</h2>
      <p class="owl" aria-hidden="true">🦉</p>
      <p>
        “Hoo-hoo! In all my years I've never met a sprout who could read my mind so well.
        The whole village is lighting lanterns for you tonight!”
      </p>
      <p class="pts score-digits">Last map: +{{ score }}</p>
      <div class="flex flex-wrap gap-3 justify-center">
        <UButton to="/leaderboard" size="lg" class="btn-3d" icon="i-lucide-trophy" label="See the leaderboard" />
        <UButton to="/village" size="lg" color="neutral" variant="soft" icon="i-lucide-map" label="Revisit any map" />
        <UButton size="lg" color="neutral" variant="ghost" label="Stay here" class="text-retro-cream" @click="emit('close')" />
      </div>
    </div>
  </div>
</template>

<style scoped>
.final {
  position: absolute; inset: 0; display: grid; place-items: center; padding: 16px; overflow: hidden;
  background: radial-gradient(circle at 50% 110%, #6b3c24 0%, #2a1f4a 45%, #0e0b24 100%);
  color: #fff8e8; text-align: center;
}
.star { position: absolute; border-radius: 999px; background: #fff3b0; animation: twinkle 2.4s ease-in-out infinite; }
@keyframes twinkle { 50% { opacity: 0.2; transform: scale(0.6); } }
.content { position: relative; display: grid; gap: 10px; max-width: 520px; }
.kicker { font-family: var(--font-display); letter-spacing: 0.25em; color: #f2b134; }
h2 { font-family: var(--font-display); font-size: clamp(1.8rem, 5vw, 2.8rem); color: #f2b134; text-shadow: 3px 3px 0 #c1440e; }
.owl { font-size: 3.5rem; animation: bob 1.6s ease-in-out infinite; }
@keyframes bob { 50% { transform: translateY(-8px) rotate(-6deg); } }
.pts { font-size: 1.6rem; color: #e8702a; }
@media (prefers-reduced-motion: reduce) { .star, .owl { animation: none; } }
</style>
