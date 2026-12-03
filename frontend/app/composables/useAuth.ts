import type { User } from '~/utils/types'

export function useAuth() {
  const user = useState<User | null>('auth:user', () => null)
  const loaded = useState<boolean>('auth:loaded', () => false)
  /** True when we couldn't ask the API who is logged in (server down), as opposed to "not logged in" (401). */
  const offline = useState<boolean>('auth:offline', () => false)

  async function refresh() {
    try {
      user.value = await $fetch<User>('/api/me')
      offline.value = false
    } catch (e) {
      const status = (e as { statusCode?: number; response?: { status?: number } })?.response?.status
        ?? (e as { statusCode?: number })?.statusCode
      user.value = null
      offline.value = status !== 401
    } finally {
      loaded.value = true
    }
  }

  async function ensureLoaded() {
    if (!loaded.value) await refresh()
  }

  async function login(email: string, password: string) {
    user.value = await $fetch<User>('/api/auth/login', { method: 'POST', body: { email, password } })
    loaded.value = true
    offline.value = false
  }

  async function register(email: string, username: string, password: string) {
    user.value = await $fetch<User>('/api/auth/register', { method: 'POST', body: { email, username, password } })
    loaded.value = true
    offline.value = false
  }

  async function logout() {
    try {
      await $fetch('/api/auth/logout', { method: 'POST' })
    } finally {
      user.value = null
      await navigateTo('/login')
    }
  }

  return { user, loaded, offline, refresh, ensureLoaded, login, register, logout }
}
