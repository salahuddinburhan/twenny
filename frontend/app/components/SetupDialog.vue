<script setup lang="ts">
/**
 * First-run pop-up: the player's own OpenAI key (required) and an optional email for password resets.
 * Opens before the login page when no key is saved, and again from Settings or when OpenAI rejects the key.
 */
const { status, open, reason, testKey, testEmail, save } = useSetup()
const toast = useToast()

const key = ref('')
const showKey = ref(false)
const model = ref('')
const showAdvanced = ref(false)

const keyTest = ref<{ ok: boolean; message: string; tested: string } | null>(null)
const testingKey = ref(false)

const address = ref('')
const appPassword = ref('')
const otherProvider = ref(false)
const smtpHost = ref('')
const smtpPort = ref<number | undefined>(587)
const emailTest = ref<{ ok: boolean; message: string } | null>(null)
const testingEmail = ref(false)

const saving = ref(false)
const error = ref('')

const configured = computed(() => !!status.value?.configured)
const fromEnv = computed(() => status.value?.key_source === 'env')

// Fill the form each time the pop-up opens (secrets are never sent back, so those fields start empty).
watch(open, (isOpen) => {
  if (!isOpen) return
  key.value = ''
  keyTest.value = null
  model.value = status.value?.model ?? 'gpt-6-luna'
  address.value = status.value?.email_address ?? ''
  appPassword.value = ''
  emailTest.value = null
  error.value = ''
}, { immediate: true })

const keyChanged = computed(() => key.value.trim().length > 0)
/** Save stays disabled until the typed key has passed the test (or the saved key is kept). */
const keyOk = computed(() =>
  keyChanged.value ? keyTest.value?.ok === true && keyTest.value.tested === key.value.trim() + '|' + model.value.trim() : configured.value,
)
const knownProvider = computed(() => /@(gmail|googlemail|outlook|hotmail|live|msn|yahoo|ymail)\.com$/i.test(address.value.trim()))
const providerName = computed(() => {
  const d = address.value.split('@')[1]?.toLowerCase() ?? ''
  if (/gmail|googlemail/.test(d)) return 'Gmail'
  if (/outlook|hotmail|live|msn/.test(d)) return 'Outlook'
  if (/yahoo|ymail/.test(d)) return 'Yahoo'
  return ''
})
const emailFilled = computed(() => address.value.trim().length > 0)

async function runKeyTest() {
  testingKey.value = true
  keyTest.value = null
  try {
    const r = await testKey(key.value.trim(), model.value.trim())
    keyTest.value = { ...r, tested: key.value.trim() + '|' + model.value.trim() }
  } catch (e) {
    keyTest.value = { ok: false, message: errorMessage(e), tested: '' }
  } finally {
    testingKey.value = false
  }
}

async function runEmailTest() {
  testingEmail.value = true
  emailTest.value = null
  try {
    emailTest.value = await testEmail({
      address: address.value.trim(),
      app_password: appPassword.value,
      ...(otherProvider.value ? { smtp_host: smtpHost.value.trim(), smtp_port: smtpPort.value } : {}),
    })
  } catch (e) {
    emailTest.value = { ok: false, message: errorMessage(e) }
  } finally {
    testingEmail.value = false
  }
}

async function submit(skipEmail: boolean) {
  error.value = ''
  saving.value = true
  try {
    await save({
      api_key: keyChanged.value ? key.value.trim() : undefined,
      model: model.value.trim() || undefined,
      skip_email: skipEmail || !emailFilled.value,
      ...(!skipEmail && emailFilled.value
        ? {
            address: address.value.trim(),
            app_password: appPassword.value || undefined,
            ...(otherProvider.value ? { smtp_host: smtpHost.value.trim(), smtp_port: smtpPort.value } : {}),
          }
        : {}),
    })
    toast.add({ title: 'All set!', description: 'Your settings are saved on this computer.', icon: 'i-lucide-party-popper', color: 'success' })
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <UModal
    v-model:open="open"
    :dismissible="configured"
    :close="configured"
    :ui="{ content: 'setup-modal max-w-xl', header: 'setup-head', title: 'setup-title', description: 'setup-desc', close: 'setup-close', body: 'setup-body', footer: 'setup-foot' }"
    title="Let's get the show on the road!"
    description="Twenny's host is powered by OpenAI. Bring your own key: it stays on this computer."
  >
    <template #body>
      <div class="space-y-6">
        <UAlert v-if="reason" color="error" variant="subtle" icon="i-lucide-key-round" :title="reason" />
        <UAlert
          v-if="fromEnv"
          color="info"
          variant="subtle"
          icon="i-lucide-terminal"
          title="Your key comes from the developer .env file."
          description="A key saved here is used until the game restarts; then the .env file wins again."
        />

        <!-- 1. OpenAI key -->
        <section class="space-y-3">
          <h3 class="step-title"><span class="step-num">1</span> Your OpenAI API key <span class="req">required</span></h3>
          <UFormField
            :label="configured ? `Saved key: ${status?.key_hint}` : 'API key'"
            :help="configured ? 'Leave empty to keep the saved key, or paste a new one.' : 'It starts with sk-. OpenAI charges your own account for each game.'"
          >
            <UInput
              v-model="key"
              :type="showKey ? 'text' : 'password'"
              placeholder="sk-…"
              aria-label="OpenAI API key"
              autocomplete="off"
              spellcheck="false"
              class="w-full"
              :ui="{ trailing: 'pe-1' }"
            >
              <template #trailing>
                <UButton
                  color="neutral"
                  variant="link"
                  size="sm"
                  :icon="showKey ? 'i-lucide-eye-off' : 'i-lucide-eye'"
                  :aria-label="showKey ? 'Hide key' : 'Show key'"
                  @click="showKey = !showKey"
                />
              </template>
            </UInput>
          </UFormField>
          <div class="flex flex-wrap items-center gap-3">
            <UButton
              color="secondary"
              icon="i-lucide-plug-zap"
              :loading="testingKey"
              :disabled="!keyChanged && !configured"
              label="Test key"
              @click="runKeyTest"
            />
            <ULink to="https://platform.openai.com/api-keys" target="_blank" class="text-sm font-bold underline">
              Where do I get a key?
            </ULink>
            <button type="button" class="text-sm underline text-muted ms-auto" @click="showAdvanced = !showAdvanced">
              {{ showAdvanced ? 'Hide advanced' : 'Advanced' }}
            </button>
          </div>
          <UAlert
            v-if="keyTest"
            :color="keyTest.ok ? 'success' : 'error'"
            variant="subtle"
            :icon="keyTest.ok ? 'i-lucide-circle-check' : 'i-lucide-circle-x'"
            :title="keyTest.message"
          />
          <UFormField v-if="showAdvanced" label="Model" help="The OpenAI model the host uses. gpt-6-luna is cheap and quick (about $0.0007 a game).">
            <UInput v-model="model" aria-label="Model" placeholder="gpt-6-luna" class="w-full" />
          </UFormField>
        </section>

        <!-- 2. Email (optional) -->
        <section class="space-y-3">
          <h3 class="step-title"><span class="step-num">2</span> Email for “Forgot password” <span class="opt">optional</span></h3>
          <p class="text-sm text-muted">
            Only needed if you want <b>Forgot password</b> to work. Twenny sends reset emails from this address.
          </p>
          <UFormField label="Email address">
            <UInput v-model="address" aria-label="Email address" type="email" placeholder="you@gmail.com" autocomplete="email" class="w-full" />
          </UFormField>
          <UFormField
            label="Email app password"
            help="This is an app password, not your normal email password. Gmail: Google Account → Security → 2-Step Verification → App passwords."
          >
            <UInput
              v-model="appPassword"
              aria-label="Email app password"
              type="password"
              autocomplete="off"
              :placeholder="status?.email_enabled && status.email_address === address ? 'Saved (leave empty to keep)' : 'abcd efgh ijkl mnop'"
              class="w-full"
            />
          </UFormField>
          <p v-if="emailFilled && knownProvider && !otherProvider" class="text-xs text-muted">
            Mail server: {{ providerName }} (found from your address).
            <button type="button" class="underline" @click="otherProvider = true">Other provider</button>
          </p>
          <p v-else-if="emailFilled && !otherProvider" class="text-xs">
            We don't recognise this provider.
            <button type="button" class="underline font-bold" @click="otherProvider = true">Other provider</button>
          </p>
          <div v-if="otherProvider" class="grid grid-cols-[1fr_7rem] gap-3">
            <UFormField label="Mail server"><UInput v-model="smtpHost" aria-label="Mail server" placeholder="smtp.example.com" class="w-full" /></UFormField>
            <UFormField label="Port"><UInput v-model.number="smtpPort" aria-label="Port" type="number" placeholder="587" class="w-full" /></UFormField>
          </div>
          <UButton
            v-if="emailFilled"
            color="neutral"
            variant="soft"
            icon="i-lucide-mail-check"
            :loading="testingEmail"
            :disabled="!appPassword"
            label="Test email"
            @click="runEmailTest"
          />
          <UAlert
            v-if="emailTest"
            :color="emailTest.ok ? 'success' : 'error'"
            variant="subtle"
            :title="emailTest.message"
          />
          <p class="text-xs text-muted">
            <UIcon name="i-lucide-info" class="align-[-2px]" />
            Without email, a forgotten password can't be recovered.
          </p>
        </section>

        <UAlert v-if="error" color="error" variant="subtle" icon="i-lucide-triangle-alert" :title="error" />
        <p class="text-xs text-muted">
          <UIcon name="i-lucide-lock" class="align-[-2px]" />
          Saved only on this computer, in your own data folder. The page never sees your full key again.
        </p>
      </div>
    </template>

    <template #footer>
      <div class="flex flex-wrap gap-3 w-full justify-end">
        <UButton
          color="neutral"
          variant="ghost"
          :disabled="!keyOk || saving"
          label="Skip email"
          @click="submit(true)"
        />
        <UButton
          class="btn-3d"
          size="lg"
          icon="i-lucide-play"
          :loading="saving"
          :disabled="!keyOk"
          label="Save and play"
          @click="submit(false)"
        />
      </div>
    </template>
  </UModal>
</template>

<style>
.setup-modal { border: 5px solid var(--color-retro-mustard); border-radius: 22px; box-shadow: 6px 6px 0 var(--color-retro-ink); }
.setup-head { background: var(--color-retro-rust); color: var(--color-retro-mustard); }
.setup-title { font-family: var(--font-display); font-size: 1.35rem; color: var(--color-retro-mustard); text-shadow: 2px 2px 0 var(--color-retro-bg); }
.setup-desc { color: var(--color-retro-cream); }
.setup-close { color: var(--color-retro-cream); }
.step-title { font-family: var(--font-display); font-size: 1.15rem; display: flex; align-items: center; gap: 8px; }
.step-num {
  display: inline-grid; place-items: center; width: 1.7rem; height: 1.7rem; border-radius: 999px;
  background: var(--color-retro-orange); color: #fff; font-size: 0.95rem;
}
.step-title .req, .step-title .opt {
  font-family: var(--font-sans); font-size: 0.65rem; font-weight: 800; letter-spacing: 0.12em; text-transform: uppercase;
  padding: 2px 8px; border-radius: 999px;
}
.step-title .req { background: var(--color-retro-rust); color: #fff; }
.step-title .opt { background: rgba(43, 27, 23, 0.1); }
</style>
