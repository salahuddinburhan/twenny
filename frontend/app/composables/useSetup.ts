/**
 * First-run setup (bring your own OpenAI key). The page never receives a saved secret back:
 * only `key_hint` (masked, last four characters).
 */
export interface SetupStatus {
  configured: boolean
  key_hint: string | null
  key_source: 'env' | 'file' | 'none'
  model: string
  email_enabled: boolean
  email_address: string | null
  smtp_host: string | null
  smtp_port: number | null
}

export interface SetupResult {
  ok: boolean
  message: string
}

export function useSetup() {
  const status = useState<SetupStatus | null>('setup:status', () => null)
  const open = useState<boolean>('setup:open', () => false)
  /** Why the pop-up was opened (e.g. "OpenAI rejected your key"), shown at the top. */
  const reason = useState<string>('setup:reason', () => '')

  async function load() {
    try {
      status.value = await $fetch<SetupStatus>('/api/setup/status')
      if (!status.value.configured) {
        reason.value = ''
        open.value = true
      }
    } catch {
      /* server down: the layout shows its own panel */
    }
    return status.value
  }

  function reopen(why = '') {
    reason.value = why
    open.value = true
  }

  const testKey = (api_key: string, model: string) =>
    $fetch<SetupResult>('/api/setup/test-key', { method: 'POST', body: { api_key, model } })

  const testEmail = (body: { address: string; app_password: string; smtp_host?: string; smtp_port?: number }) =>
    $fetch<SetupResult>('/api/setup/test-email', { method: 'POST', body })

  async function save(body: Record<string, unknown>) {
    status.value = await $fetch<SetupStatus>('/api/setup/save', { method: 'POST', body })
    open.value = false
    reason.value = ''
    return status.value
  }

  return { status, open, reason, load, reopen, testKey, testEmail, save }
}
