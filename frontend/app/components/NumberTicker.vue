<script setup lang="ts">
/** Counts up from 0 to `value` with an ease-out curve (shows the value at once with reduced motion). */
const props = withDefaults(defineProps<{ value: number; duration?: number; delay?: number }>(), {
  duration: 1400,
  delay: 0,
})

const shown = ref(0)
let frame = 0
let timer: ReturnType<typeof setTimeout> | undefined

function run(target: number) {
  cancelAnimationFrame(frame)
  clearTimeout(timer)
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    shown.value = target
    return
  }
  const from = shown.value
  timer = setTimeout(() => {
    const start = performance.now()
    const step = (now: number) => {
      const p = Math.min(1, (now - start) / props.duration)
      shown.value = Math.round(from + (target - from) * (1 - Math.pow(1 - p, 3)))
      if (p < 1) frame = requestAnimationFrame(step)
    }
    frame = requestAnimationFrame(step)
  }, props.delay)
}

onMounted(() => run(props.value))
watch(() => props.value, run)
onBeforeUnmount(() => {
  cancelAnimationFrame(frame)
  clearTimeout(timer)
})
</script>

<template>
  <span aria-live="polite">{{ shown }}</span>
</template>
