/**
 * Game-show sound effects, synthesised live with the Web Audio API (no audio files).
 * Every sound is a few oscillators or a burst of noise shaped by an envelope.
 * Sound can be muted from the header; the choice is remembered in localStorage.
 */
export type Sfx =
  | 'click'
  | 'start'
  | 'yes'
  | 'no'
  | 'sometimes'
  | 'unsure'
  | 'hintUnlock'
  | 'hint'
  | 'wrong'
  | 'win'
  | 'lose'
  | 'warning'
  | 'step'
  | 'talk'
  | 'unlock'

const STORAGE_KEY = 'tq:sound'

let ctx: AudioContext | null = null
let master: GainNode | null = null
let thinkingTimer: ReturnType<typeof setInterval> | null = null

function audio() {
  if (import.meta.server) return null
  if (!ctx) {
    const AC = window.AudioContext ?? (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext
    if (!AC) return null
    ctx = new AC()
    master = ctx.createGain()
    master.gain.value = 0.45
    master.connect(ctx.destination)
  }
  if (ctx.state === 'suspended') void ctx.resume()
  return ctx
}

interface ToneOpts {
  freq: number
  /** Slide to this frequency by the end of the note. */
  to?: number
  type?: OscillatorType
  start?: number
  dur: number
  vol?: number
  /** Vibrato depth in Hz (and speed in Hz). */
  vibrato?: number
  vibratoRate?: number
  /** Low-pass filter cutoff, for softer, brassier tones. */
  lowpass?: number
}

function tone(c: AudioContext, o: ToneOpts) {
  const t0 = c.currentTime + (o.start ?? 0)
  const osc = c.createOscillator()
  const gain = c.createGain()
  osc.type = o.type ?? 'sine'
  osc.frequency.setValueAtTime(o.freq, t0)
  if (o.to) osc.frequency.exponentialRampToValueAtTime(o.to, t0 + o.dur)

  if (o.vibrato) {
    const lfo = c.createOscillator()
    const depth = c.createGain()
    lfo.frequency.value = o.vibratoRate ?? 6
    depth.gain.value = o.vibrato
    lfo.connect(depth).connect(osc.frequency)
    lfo.start(t0)
    lfo.stop(t0 + o.dur)
  }

  // quick attack, smooth release: no clicks
  const vol = o.vol ?? 0.3
  gain.gain.setValueAtTime(0.0001, t0)
  gain.gain.exponentialRampToValueAtTime(vol, t0 + 0.015)
  gain.gain.setValueAtTime(vol, t0 + Math.max(0.02, o.dur * 0.6))
  gain.gain.exponentialRampToValueAtTime(0.0001, t0 + o.dur)

  let out: AudioNode = osc
  if (o.lowpass) {
    const f = c.createBiquadFilter()
    f.type = 'lowpass'
    f.frequency.value = o.lowpass
    out = osc.connect(f)
  }
  out.connect(gain).connect(master!)
  osc.start(t0)
  osc.stop(t0 + o.dur + 0.05)
}

/** A burst of filtered white noise: drum hits, applause, whooshes. */
function noise(c: AudioContext, { start = 0, dur = 0.2, vol = 0.2, band = 1200, q = 0.8 } = {}) {
  const t0 = c.currentTime + start
  const buf = c.createBuffer(1, Math.ceil(c.sampleRate * dur), c.sampleRate)
  const data = buf.getChannelData(0)
  for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1
  const src = c.createBufferSource()
  src.buffer = buf
  const filter = c.createBiquadFilter()
  filter.type = 'bandpass'
  filter.frequency.value = band
  filter.Q.value = q
  const gain = c.createGain()
  gain.gain.setValueAtTime(vol, t0)
  gain.gain.exponentialRampToValueAtTime(0.0001, t0 + dur)
  src.connect(filter).connect(gain).connect(master!)
  src.start(t0)
}

// note frequencies used below
const N = { C4: 261.6, E4: 329.6, G4: 392, A4: 440, Bb3: 233.1, A3: 220, Ab3: 207.7, G3: 196, C5: 523.3, E5: 659.3, G5: 784, C6: 1046.5, E6: 1318.5, G6: 1568 }

const SOUNDS: Record<Sfx, (c: AudioContext) => void> = {
  /** button blip */
  click: (c) => tone(c, { freq: 880, to: 1320, type: 'square', dur: 0.06, vol: 0.08, lowpass: 3000 }),

  /** "Let's play!" jingle */
  start: (c) => {
    ;[N.C5, N.E5, N.G5].forEach((f, i) => tone(c, { freq: f, type: 'square', start: i * 0.09, dur: 0.12, vol: 0.12, lowpass: 2500 }))
    tone(c, { freq: N.C6, type: 'square', start: 0.27, dur: 0.35, vol: 0.14, lowpass: 2500, vibrato: 8 })
    noise(c, { start: 0.27, dur: 0.15, vol: 0.12, band: 6000 }) // cymbal tap
  },

  /** correct-answer bell: ding-DING! */
  yes: (c) => {
    tone(c, { freq: N.E6, dur: 0.35, vol: 0.22 })
    tone(c, { freq: N.E6 * 2, dur: 0.2, vol: 0.05 }) // shimmer
    tone(c, { freq: N.G6, start: 0.12, dur: 0.6, vol: 0.25 })
    tone(c, { freq: N.G6 * 2, start: 0.12, dur: 0.3, vol: 0.05 })
  },

  /** quiz buzzer */
  no: (c) => {
    tone(c, { freq: 110, type: 'sawtooth', dur: 0.45, vol: 0.18, lowpass: 900, vibrato: 4, vibratoRate: 30 })
    tone(c, { freq: 116, type: 'square', dur: 0.45, vol: 0.1, lowpass: 700 })
  },

  /** wobbly "ehh, sometimes" slide */
  sometimes: (c) => {
    tone(c, { freq: N.A4, to: N.E5, type: 'triangle', dur: 0.22, vol: 0.2 })
    tone(c, { freq: N.E5, to: N.A4, type: 'triangle', start: 0.22, dur: 0.3, vol: 0.2, vibrato: 12, vibratoRate: 9 })
  },

  /** cartoon "boing?" */
  unsure: (c) => {
    tone(c, { freq: 180, to: 520, type: 'sine', dur: 0.25, vol: 0.25, vibrato: 25, vibratoRate: 14 })
    tone(c, { freq: 520, to: 300, type: 'sine', start: 0.25, dur: 0.2, vol: 0.18 })
  },

  /** magic sparkle when the hint unlocks */
  hintUnlock: (c) => {
    ;[N.C5, N.E5, N.G5, N.C6, N.E6, N.G6].forEach((f, i) =>
      tone(c, { freq: f, type: 'triangle', start: i * 0.06, dur: 0.3, vol: 0.12 }),
    )
  },

  /** whoosh + chime when the host gives the hint */
  hint: (c) => {
    noise(c, { dur: 0.35, vol: 0.12, band: 2500, q: 2 })
    tone(c, { freq: N.G5, start: 0.15, dur: 0.5, vol: 0.18, vibrato: 6 })
    tone(c, { freq: N.C6, start: 0.25, dur: 0.6, vol: 0.15 })
  },

  /** wrong guess: double "eh-eh" buzz */
  wrong: (c) => {
    tone(c, { freq: 150, type: 'square', dur: 0.16, vol: 0.12, lowpass: 1200 })
    tone(c, { freq: 150, type: 'square', start: 0.2, dur: 0.28, vol: 0.12, lowpass: 1200 })
  },

  /** tension beep when only a few questions are left */
  warning: (c) => {
    tone(c, { freq: 988, type: 'square', dur: 0.08, vol: 0.07, lowpass: 2500 })
    tone(c, { freq: 988, type: 'square', start: 0.14, dur: 0.08, vol: 0.07, lowpass: 2500 })
  },

  /** soft footstep on grass */
  step: (c) => noise(c, { dur: 0.05, vol: 0.05, band: 500 + Math.random() * 300, q: 1.5 }),

  /** "hoo?" when you walk up to the elder and press X */
  talk: (c) => {
    tone(c, { freq: 392, to: 520, type: 'sine', dur: 0.18, vol: 0.18, vibrato: 6 })
    tone(c, { freq: 520, to: 440, type: 'sine', start: 0.2, dur: 0.22, vol: 0.16 })
  },

  /** a new map is unlocked: music-box twinkle */
  unlock: (c) => {
    ;[N.C5, N.G5, N.E5, N.C6, N.G5, N.E6].forEach((f, i) =>
      tone(c, { freq: f, type: 'sine', start: i * 0.11, dur: 0.5, vol: 0.14 }),
    )
    tone(c, { freq: N.C6 * 2, type: 'sine', start: 0.7, dur: 0.8, vol: 0.06, vibrato: 4 })
  },

  /** drumroll → brass fanfare → applause */
  win: (c) => {
    for (let i = 0; i < 14; i++) noise(c, { start: i * 0.045, dur: 0.05, vol: 0.06 + i * 0.008, band: 1800, q: 1.2 })
    const s = 0.65
    const brass = { type: 'sawtooth' as OscillatorType, lowpass: 2200, vol: 0.11 }
    tone(c, { ...brass, freq: N.G4, start: s, dur: 0.14 })
    tone(c, { ...brass, freq: N.G4, start: s + 0.16, dur: 0.14 })
    tone(c, { ...brass, freq: N.G4, start: s + 0.32, dur: 0.14 })
    tone(c, { ...brass, freq: N.C5, start: s + 0.48, dur: 0.9, vibrato: 5 })
    tone(c, { ...brass, freq: N.E5, start: s + 0.48, dur: 0.9, vibrato: 5, vol: 0.08 })
    tone(c, { ...brass, freq: N.G5, start: s + 0.48, dur: 0.9, vibrato: 5, vol: 0.07 })
    noise(c, { start: s + 0.48, dur: 0.6, vol: 0.15, band: 7000 }) // cymbal crash
    // applause: lots of tiny random claps
    for (let i = 0; i < 70; i++) {
      noise(c, { start: s + 0.7 + Math.random() * 1.8, dur: 0.03, vol: 0.05 + Math.random() * 0.05, band: 1500 + Math.random() * 2500, q: 1.5 })
    }
  },

  /** sad trombone: wah, wah, wah, waaaaah */
  lose: (c) => {
    const tb = { type: 'sawtooth' as OscillatorType, lowpass: 1100, vol: 0.18 }
    tone(c, { ...tb, freq: N.Bb3, to: N.Bb3 * 0.97, dur: 0.38 })
    tone(c, { ...tb, freq: N.A3, to: N.A3 * 0.97, start: 0.42, dur: 0.38 })
    tone(c, { ...tb, freq: N.Ab3, to: N.Ab3 * 0.97, start: 0.84, dur: 0.38 })
    tone(c, { ...tb, freq: N.G3, to: N.G3 * 0.96, start: 1.26, dur: 1.2, vibrato: 7, vibratoRate: 5 })
  },
}

export function useSfx() {
  const enabled = useState<boolean>('sfx:enabled', () => {
    if (import.meta.server) return true
    return localStorage.getItem(STORAGE_KEY) !== 'off'
  })

  function play(name: Sfx) {
    if (!enabled.value) return
    const c = audio()
    if (!c) return
    try {
      SOUNDS[name](c)
    } catch {
      /* sound is a bonus; never break the game over it */
    }
  }

  /**
   * The elder's voice: a quick little blip per letter, pitched around `base` (cosy-village "babble").
   * Call once per visible letter; it skips spaces and punctuation.
   */
  function babble(ch: string, base = 520) {
    if (!enabled.value || !/[a-z0-9]/i.test(ch)) return
    const c = audio()
    if (!c) return
    const vowel = /[aeiou]/i.test(ch)
    const freq = base * (vowel ? 1.2 : 1) * (0.85 + ((ch.toLowerCase().charCodeAt(0) * 7) % 30) / 100)
    tone(c, { freq, to: freq * 0.92, type: 'triangle', dur: 0.06, vol: 0.07 })
  }

  /** Soft clock ticking while the host thinks. */
  function startThinking() {
    stopThinking()
    if (!enabled.value) return
    let tick = false
    const beat = () => {
      const c = audio()
      if (!c || !enabled.value) return
      tone(c, { freq: tick ? 1400 : 1000, type: 'square', dur: 0.03, vol: 0.05, lowpass: 3000 })
      tick = !tick
    }
    beat()
    thinkingTimer = setInterval(beat, 320)
  }

  function stopThinking() {
    if (thinkingTimer) clearInterval(thinkingTimer)
    thinkingTimer = null
  }

  function toggle() {
    enabled.value = !enabled.value
    localStorage.setItem(STORAGE_KEY, enabled.value ? 'on' : 'off')
    if (enabled.value) play('click')
    else stopThinking()
  }

  return { enabled, play, babble, startThinking, stopThinking, toggle }
}
