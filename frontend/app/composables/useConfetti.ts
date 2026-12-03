import confetti from 'canvas-confetti'

const RETRO_COLOURS = ['#E8702A', '#F2B134', '#2A9D8F', '#F4E1C1', '#C1440E']

/** A game-show confetti burst in the retro palette (skipped with reduced motion). */
export function useConfetti() {
  function celebrate() {
    if (import.meta.server) return
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return

    confetti({ particleCount: 140, spread: 80, startVelocity: 48, origin: { y: 0.55 }, colors: RETRO_COLOURS })
    const end = Date.now() + 1600
    const side = () => {
      confetti({ particleCount: 6, angle: 60, spread: 60, origin: { x: 0, y: 0.7 }, colors: RETRO_COLOURS })
      confetti({ particleCount: 6, angle: 120, spread: 60, origin: { x: 1, y: 0.7 }, colors: RETRO_COLOURS })
      if (Date.now() < end) requestAnimationFrame(side)
    }
    side()
  }
  return { celebrate }
}
