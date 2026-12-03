<script setup lang="ts">
/**
 * The '70s host: afro, moustache, bow tie and microphone, drawn in inline SVG.
 * Mouth, eyebrows and eyes change per mood, and the whole body animates:
 * hop (yes / correct / hint), head shake (no / wrong), sway (sometimes),
 * tilt (unsure), bob (thinking) and a grey droop (lose).
 */
import type { HostMood } from '~/utils/host'

defineProps<{ mood: HostMood }>()
</script>

<template>
  <div class="host" :data-mood="mood" role="img" :aria-label="`The host looks ${mood}`">
    <svg viewBox="0 0 200 240" aria-hidden="true">
      <!-- suit, shirt, neck -->
      <path d="M30 240 Q40 170 100 165 Q160 170 170 240Z" fill="#C1440E" />
      <path d="M100 168 L82 240 H118Z" fill="#F4E1C1" />
      <rect x="88" y="140" width="24" height="30" fill="#D9A06A" />
      <!-- afro -->
      <circle cx="100" cy="78" r="66" fill="#7A4523" stroke="#120c0a" stroke-width="3" />
      <circle cx="42" cy="98" r="26" fill="#7A4523" stroke="#120c0a" stroke-width="3" />
      <circle cx="158" cy="98" r="26" fill="#7A4523" stroke="#120c0a" stroke-width="3" />
      <!-- face -->
      <ellipse cx="100" cy="102" rx="44" ry="52" fill="#E8B07A" />
      <rect x="56" y="88" width="10" height="34" rx="5" fill="#3B2314" />
      <rect x="134" y="88" width="10" height="34" rx="5" fill="#3B2314" />
      <rect class="brow brow-l" x="70" y="76" width="22" height="6" rx="3" fill="#3B2314" />
      <rect class="brow brow-r" x="108" y="76" width="22" height="6" rx="3" fill="#3B2314" />
      <ellipse cx="81" cy="94" rx="9" ry="10" fill="#fff" />
      <ellipse cx="119" cy="94" rx="9" ry="10" fill="#fff" />
      <g class="pupils">
        <circle cx="81" cy="95" r="4.5" fill="#2B1B17" />
        <circle cx="119" cy="95" r="4.5" fill="#2B1B17" />
      </g>
      <path d="M100 100 Q107 112 98 114" stroke="#B9804F" stroke-width="3" fill="none" stroke-linecap="round" />
      <path d="M76 122 Q100 108 124 122 Q112 128 100 122 Q88 128 76 122Z" fill="#3B2314" />
      <!-- mouths: one is shown per mood -->
      <path class="m m-smile" d="M86 132 Q100 142 114 132" stroke="#7A2E12" stroke-width="4" fill="none" stroke-linecap="round" />
      <path class="m m-grin" d="M82 128 Q100 154 118 128Z" fill="#7A2E12" />
      <path class="m m-frown" d="M86 140 Q100 128 114 140" stroke="#7A2E12" stroke-width="4" fill="none" stroke-linecap="round" />
      <path class="m m-flat" d="M88 134 H112" stroke="#7A2E12" stroke-width="4" stroke-linecap="round" />
      <path class="m m-wavy" d="M82 134 q6 -6 12 0 t12 0 t12 0" stroke="#7A2E12" stroke-width="4" fill="none" stroke-linecap="round" />
      <ellipse class="m m-o" cx="100" cy="135" rx="6" ry="7" fill="#7A2E12" />
      <!-- bow tie and microphone -->
      <path d="M84 178 L100 188 L116 178 L116 198 L100 188 L84 198Z" fill="#F2B134" stroke="#2B1B17" stroke-width="2" />
      <rect x="150" y="150" width="8" height="60" rx="4" fill="#555" transform="rotate(-20 154 180)" />
      <ellipse cx="146" cy="146" rx="13" ry="16" fill="#aaa" stroke="#555" stroke-width="2" transform="rotate(-20 146 146)" />
    </svg>
  </div>
</template>

<style scoped>
.host svg { width: min(200px, 42vw); height: auto; display: block; transform-origin: 50% 90%; }

.m { display: none; }
[data-mood='idle'] .m-smile, [data-mood='hint'] .m-smile,
[data-mood='yes'] .m-grin, [data-mood='correct'] .m-grin,
[data-mood='no'] .m-frown, [data-mood='wrong'] .m-frown, [data-mood='lose'] .m-frown,
[data-mood='sometimes'] .m-wavy, [data-mood='unsure'] .m-flat, [data-mood='thinking'] .m-o { display: inline; }

.brow { transform-box: fill-box; transform-origin: center; transition: transform 0.3s; }
[data-mood='no'] .brow-l, [data-mood='wrong'] .brow-l { transform: translateY(3px) rotate(18deg); }
[data-mood='no'] .brow-r, [data-mood='wrong'] .brow-r { transform: translateY(3px) rotate(-18deg); }
[data-mood='sometimes'] .brow-l, [data-mood='unsure'] .brow-l { transform: translateY(-6px) rotate(-10deg); }
[data-mood='unsure'] .brow-r { transform: translateY(-2px); }
[data-mood='yes'] .brow, [data-mood='correct'] .brow, [data-mood='hint'] .brow { transform: translateY(-6px); }
[data-mood='lose'] .brow-l { transform: rotate(-16deg); }
[data-mood='lose'] .brow-r { transform: rotate(16deg); }

.pupils { transition: transform 0.3s; }
[data-mood='thinking'] .pupils { transform: translate(4px, -4px); }
[data-mood='unsure'] .pupils { transform: translateX(-4px); }
[data-mood='lose'] .pupils { transform: translateY(3px); }

[data-mood='yes'] svg { animation: hop 0.45s ease 2; }
[data-mood='correct'] svg { animation: hop 0.4s ease 5; }
[data-mood='hint'] svg { animation: hop 0.5s ease 1; }
[data-mood='no'] svg, [data-mood='wrong'] svg { animation: shake 0.5s ease 2; }
[data-mood='sometimes'] svg { animation: sway 1.4s ease-in-out infinite; }
[data-mood='unsure'] svg { animation: tilt 0.6s ease forwards; }
[data-mood='thinking'] svg { animation: ponder 1.6s ease-in-out infinite; }
[data-mood='lose'] svg { animation: droop 0.9s ease forwards; }

@keyframes hop { 0%, 100% { transform: translateY(0); } 40% { transform: translateY(-18px) scale(1.03); } }
@keyframes shake { 0%, 100% { transform: rotate(0); } 25% { transform: rotate(-7deg); } 75% { transform: rotate(7deg); } }
@keyframes sway { 0%, 100% { transform: rotate(-5deg); } 50% { transform: rotate(5deg); } }
@keyframes tilt { to { transform: rotate(-9deg); } }
@keyframes ponder { 0%, 100% { transform: rotate(0) translateY(0); } 50% { transform: rotate(4deg) translateY(-4px); } }
@keyframes droop { to { transform: translateY(10px) rotate(-5deg); filter: grayscale(0.7) brightness(0.8); } }
</style>
