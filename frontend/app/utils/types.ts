export interface User {
  email: string
  username: string
  in_game_id: string
  created_at: string
  village_level?: number
}

export interface HistoryLine {
  who: 'you' | 'host'
  text: string
}

/** Exactly what the engine's Store.view() returns, plus `score` (null until finished). */
export interface GameView {
  id: string
  category: string
  history: HistoryLine[]
  used: number
  max: number
  status: 'playing' | 'won' | 'lost'
  hint_ready: boolean
  answer: string | null
  score: number | null
  mode?: 'classic' | 'village'
  level?: number | null
}

export interface VillageProgress {
  unlocked: number
  completed: boolean
  maps: number
  /** map number -> id of the game in progress there */
  active: Record<string, string>
}

export interface Stats {
  games_played: number
  wins: number
  losses: number
  win_rate: number
  avg_turns_per_win: number | null
  best_score: number | null
  total_score: number
  current_win_streak: number
  best_win_streak: number
  hint_usage_rate: number
  last_10: {
    game_id: string
    status: 'won' | 'lost'
    score: number
    used: number
    hinted: boolean
    category: string
    answer: string
    finished_at: string
  }[]
  wins_by_category: { category: string; played: number; wins: number }[]
}

export type Period = 'daily' | 'weekly' | 'all'

export interface LeaderboardEntry {
  rank: number
  username: string
  in_game_id: string
  total_score: number
  wins: number
  games: number
  is_me: boolean
}

export interface Leaderboard {
  period: Period
  since: string | null
  timezone: string
  entries: LeaderboardEntry[]
  me: LeaderboardEntry | null
}
