import type { GameView } from '~/utils/types'

export type HostMood =
  | 'idle'
  | 'thinking'
  | 'yes'
  | 'no'
  | 'sometimes'
  | 'unsure'
  | 'hint'
  | 'correct'
  | 'wrong'
  | 'lose'

/**
 * Reads the host's mood from the engine's own words (the last host line).
 * The engine replies: yes/no/sometimes/unsure (or "unclear"), "Hint: …",
 * "Congratulations! …", "Nope, …", or "Out of questions. It was …".
 */
export function moodFromHostLine(text: string | undefined): HostMood {
  if (!text) return 'idle'
  const t = text.trim().toLowerCase()
  if (t === 'yes' || t === 'no' || t === 'sometimes' || t === 'unsure') return t
  if (t === 'unclear') return 'unsure'
  if (t.startsWith('hint:')) return 'hint'
  if (t.startsWith('congratulations')) return 'correct'
  if (t.startsWith('nope')) return 'wrong'
  if (t.startsWith('out of questions')) return 'lose'
  return 'idle'
}

export function moodFromGame(game: GameView | null): HostMood {
  if (!game) return 'idle'
  if (game.status === 'won') return 'correct'
  if (game.status === 'lost') return 'lose'
  const lastHost = [...game.history].reverse().find((l) => l.who === 'host')
  return moodFromHostLine(lastHost?.text)
}

/** What the host says in the speech bubble for a mood. */
export function bubbleText(mood: HostMood, game: GameView | null): string {
  switch (mood) {
    case 'thinking': return 'Hmm… let me think…'
    case 'yes': return 'YES!'
    case 'no': return 'NO!'
    case 'sometimes': return 'SOMETIMES…'
    case 'unsure': return "Hmm… I'm not sure!"
    case 'hint': {
      const hint = [...(game?.history ?? [])].reverse().find((l) => l.who === 'host' && l.text.startsWith('Hint:'))
      return hint ? hint.text : 'Here comes a hint!'
    }
    case 'correct': return 'CORRECT!'
    case 'wrong': return 'Ooh, not quite!'
    case 'lose': return 'Out of questions!'
    default: return game && game.history.length ? 'Your turn, contestant!' : 'Welcome, contestant! Ask me anything.'
  }
}

/** Friendlier transcript text for the host's one-word answers. */
export function transcriptText(line: { who: string; text: string }): string {
  if (line.who !== 'host') return line.text
  const short: Record<string, string> = {
    yes: 'Yes!',
    no: 'No!',
    sometimes: 'Sometimes…',
    unsure: "I'm not sure.",
    unclear: "I'm not sure.",
  }
  return short[line.text.trim().toLowerCase()] ?? line.text
}
