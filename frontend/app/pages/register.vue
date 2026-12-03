<script setup lang="ts">
import type { FormError } from '@nuxt/ui'

useHead({ title: 'Sign up' })

const { register } = useAuth()
const toast = useToast()

const state = reactive({ email: '', username: '', password: '', confirm: '' })
const error = ref('')
const loading = ref(false)

function validate(s: typeof state): FormError[] {
  const errors: FormError[] = []
  if (!/^\S+@\S+\.\S+$/.test(s.email.trim())) errors.push({ name: 'email', message: 'Enter a valid email.' })
  if (!/^[A-Za-z0-9_]{3,20}$/.test(s.username.trim()))
    errors.push({ name: 'username', message: '3–20 characters: letters, numbers or underscore.' })
  if (s.password.length < 8) errors.push({ name: 'password', message: 'At least 8 characters.' })
  if (s.confirm !== s.password) errors.push({ name: 'confirm', message: "Passwords don't match." })
  return errors
}

async function onSubmit() {
  error.value = ''
  loading.value = true
  try {
    await register(state.email.trim(), state.username.trim(), state.password)
    const { user } = useAuth()
    toast.add({ title: 'Account created', description: `Your in-game ID is ${user.value?.in_game_id}.`, color: 'success' })
    await navigateTo('/')
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthCard title="Create an account" description="Sign up to get your in-game ID and join the leaderboard.">
    <UForm :state="state" :validate="validate" class="space-y-4" @submit="onSubmit">
      <UFormField label="Email" name="email">
        <UInput v-model="state.email" type="email" autocomplete="email" class="w-full" />
      </UFormField>
      <UFormField label="Username" name="username" help="3–20 characters: letters, numbers or underscore.">
        <UInput v-model="state.username" autocomplete="username" maxlength="20" class="w-full" />
      </UFormField>
      <UFormField label="Password" name="password" help="At least 8 characters.">
        <UInput v-model="state.password" type="password" autocomplete="new-password" class="w-full" />
      </UFormField>
      <UFormField label="Confirm password" name="confirm">
        <UInput v-model="state.confirm" type="password" autocomplete="new-password" class="w-full" />
      </UFormField>
      <UAlert v-if="error" color="error" variant="subtle" :title="error" />
      <UButton type="submit" block size="xl" class="btn-3d" :loading="loading" label="Sign up" />
    </UForm>
    <template #footer>
      <p>Already have an account? <NuxtLink to="/login">Log in</NuxtLink></p>
    </template>
  </AuthCard>
</template>
