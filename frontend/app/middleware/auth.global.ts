// Every page needs a login except the auth pages; logged-in users skip login/register/forgot.
export default defineNuxtRouteMiddleware(async (to) => {
  const { user, loaded, offline, ensureLoaded, refresh } = useAuth()
  const setup = useSetup()
  // First run: ask for the player's OpenAI key before anything else (the pop-up opens itself).
  if (!setup.status.value) await setup.load()
  // Server was down last time: ask again on every navigation so the app recovers by itself.
  if (loaded.value && offline.value) await refresh()
  else await ensureLoaded()
  // Still down: stay on the page; the layout shows a "can't reach the server" panel instead.
  if (offline.value) return

  if (!user.value && !PUBLIC_PATHS.includes(to.path)) {
    return navigateTo({ path: '/login', query: to.fullPath === '/' ? {} : { redirect: to.fullPath } })
  }
  if (user.value && GUEST_ONLY_PATHS.includes(to.path)) {
    return navigateTo('/')
  }
})
