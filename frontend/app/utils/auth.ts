/** Pages anyone can open. */
export const PUBLIC_PATHS = ['/login', '/register', '/forgot-password', '/reset-password']

/** Public pages that logged-in users are sent away from. (/reset-password stays open: it comes from an email link.) */
export const GUEST_ONLY_PATHS = ['/login', '/register', '/forgot-password']

/** Turn a FastAPI error (string detail or validation list) into one readable message. */
export function errorMessage(err: unknown, fallback = 'Something went wrong. Please try again.'): string {
  const e = err as { data?: { detail?: unknown }; statusCode?: number } | undefined
  const detail = e?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail.length) {
    const msg = (detail[0] as { msg?: unknown })?.msg
    if (typeof msg === 'string') return msg.replace(/^Value error, /, '')
  }
  if (e?.statusCode === 502 || e?.statusCode === 503 || e?.statusCode === 504) {
    return 'The game server is not reachable right now. Please try again.'
  }
  return fallback
}

/** Only follow redirects to our own pages. */
export function safeRedirect(value: unknown): string {
  return typeof value === 'string' && value.startsWith('/') && !value.startsWith('//') ? value : '/'
}
