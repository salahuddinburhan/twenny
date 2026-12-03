<script setup lang="ts">
import type { FormError } from '@nuxt/ui'
import type { User } from '~/utils/types'

useHead({ title: 'Settings' })

const { user, logout } = useAuth()
const { status: setupStatus, load: loadSetup, reopen: reopenSetup } = useSetup()
onMounted(loadSetup)
const api = useApi()
const toast = useToast()

// ---- username ----
const nameState = reactive({ username: user.value?.username ?? '' })
const nameError = ref('')
const savingName = ref(false)

function validateName(s: typeof nameState): FormError[] {
  return /^[A-Za-z0-9_]{3,20}$/.test(s.username.trim())
    ? []
    : [{ name: 'username', message: '3–20 characters: letters, numbers or underscore.' }]
}

async function saveName() {
  nameError.value = ''
  savingName.value = true
  try {
    user.value = await api<User>('/api/me/username', { method: 'PATCH', body: { username: nameState.username.trim() } })
    toast.add({ title: 'Username updated', color: 'success' })
  } catch (e) {
    nameError.value = errorMessage(e)
  } finally {
    savingName.value = false
  }
}

// ---- password ----
const pwState = reactive({ current: '', next: '', confirm: '' })
const pwError = ref('')
const savingPw = ref(false)

function validatePw(s: typeof pwState): FormError[] {
  const errors: FormError[] = []
  if (!s.current) errors.push({ name: 'current', message: 'Enter your current password.' })
  if (s.next.length < 8) errors.push({ name: 'next', message: 'At least 8 characters.' })
  if (s.confirm !== s.next) errors.push({ name: 'confirm', message: "Passwords don't match." })
  return errors
}

async function savePassword() {
  pwError.value = ''
  savingPw.value = true
  try {
    await api('/api/me/password', { method: 'POST', body: { current_password: pwState.current, new_password: pwState.next } })
    Object.assign(pwState, { current: '', next: '', confirm: '' })
    toast.add({ title: 'Password changed', description: 'Other devices have been signed out.', color: 'success' })
  } catch (e) {
    pwError.value = errorMessage(e)
  } finally {
    savingPw.value = false
  }
}
</script>

<template>
  <div class="mx-auto max-w-xl space-y-8">
    <h1 class="retro-title text-4xl text-center">Settings</h1>

    <section class="retro-panel overflow-hidden">
      <header class="retro-panel-head"><h2 class="text-xl">Your account</h2></header>
      <dl class="p-6 grid gap-4 sm:grid-cols-2">
        <div>
          <dt class="text-xs font-extrabold tracking-widest text-muted">EMAIL</dt>
          <dd class="font-bold break-all">{{ user?.email }}</dd>
        </div>
        <div>
          <dt class="text-xs font-extrabold tracking-widest text-muted">IN-GAME ID</dt>
          <dd class="score-digits text-lg">{{ user?.in_game_id }}</dd>
          <dd class="text-xs text-muted">Your ID is permanent and can't be changed.</dd>
        </div>
      </dl>
    </section>

    <section class="retro-panel overflow-hidden">
      <header class="retro-panel-head"><h2 class="text-xl">OpenAI key &amp; email</h2></header>
      <div class="p-6 space-y-4">
        <dl class="grid gap-4 sm:grid-cols-2">
          <div>
            <dt class="text-xs font-extrabold tracking-widest text-muted">OPENAI KEY</dt>
            <dd class="font-bold font-mono">{{ setupStatus?.key_hint ?? 'Not set' }}</dd>
            <dd class="text-xs text-muted">Model: {{ setupStatus?.model }}</dd>
          </div>
          <div>
            <dt class="text-xs font-extrabold tracking-widest text-muted">PASSWORD-RESET EMAIL</dt>
            <dd class="font-bold break-all">{{ setupStatus?.email_enabled ? setupStatus.email_address : 'Off' }}</dd>
          </div>
        </dl>
        <p class="text-xs text-muted">
          Your key is your own: OpenAI charges your account for each game. It is saved only on this computer.
        </p>
        <UButton size="lg" color="secondary" class="btn-3d" icon="i-lucide-key-round" label="Change key or email" @click="reopenSetup()" />
      </div>
    </section>

    <section class="retro-panel overflow-hidden">
      <header class="retro-panel-head"><h2 class="text-xl">Change username</h2></header>
      <UForm :state="nameState" :validate="validateName" class="p-6 space-y-4" @submit="saveName">
        <UFormField label="Username" name="username" help="3–20 characters: letters, numbers or underscore.">
          <UInput v-model="nameState.username" maxlength="20" autocomplete="username" class="w-full" />
        </UFormField>
        <UAlert v-if="nameError" color="error" variant="subtle" :title="nameError" />
        <UButton type="submit" size="lg" class="btn-3d" :loading="savingName" label="Save username" />
      </UForm>
    </section>

    <section class="retro-panel overflow-hidden">
      <header class="retro-panel-head"><h2 class="text-xl">Change password</h2></header>
      <UForm :state="pwState" :validate="validatePw" class="p-6 space-y-4" @submit="savePassword">
        <UFormField label="Current password" name="current">
          <UInput v-model="pwState.current" type="password" autocomplete="current-password" class="w-full" />
        </UFormField>
        <UFormField label="New password" name="next" help="At least 8 characters.">
          <UInput v-model="pwState.next" type="password" autocomplete="new-password" class="w-full" />
        </UFormField>
        <UFormField label="Confirm new password" name="confirm">
          <UInput v-model="pwState.confirm" type="password" autocomplete="new-password" class="w-full" />
        </UFormField>
        <UAlert v-if="pwError" color="error" variant="subtle" :title="pwError" />
        <UButton type="submit" size="lg" class="btn-3d" :loading="savingPw" label="Change password" />
      </UForm>
    </section>

    <div class="text-center">
      <UButton size="lg" color="error" class="btn-3d" icon="i-lucide-log-out" label="Log out" @click="logout" />
    </div>
  </div>
</template>
