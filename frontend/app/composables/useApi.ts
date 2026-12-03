/**
 * $fetch for logged-in API calls. If the session has expired (401), clear the user
 * and send them to the login page, coming back here afterwards.
 */
export function useApi() {
  const { user } = useAuth()
  const { reopen } = useSetup()
  const router = useRouter()

  return $fetch.create({
    onResponseError({ response }) {
      // 424: OpenAI rejected the player's key (revoked, no credit): reopen the setup pop-up.
      if (response.status === 424) {
        reopen((response._data as { detail?: string })?.detail ?? 'OpenAI rejected your API key.')
        return
      }
      if (response.status !== 401) return
      user.value = null
      const current = router.currentRoute.value
      if (!PUBLIC_PATHS.includes(current.path)) {
        navigateTo({ path: '/login', query: { redirect: current.fullPath } })
      }
    },
  })
}
