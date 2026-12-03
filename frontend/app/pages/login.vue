<script setup lang="ts">
import type { FormError } from '@nuxt/ui'

useHead({ title: 'Log in' })

const { status: setupStatus, reopen: reopenSetup } = useSetup()

const { login } = useAuth()
const route = useRoute()

const state = reactive({ email: '', password: '' })
const error = ref('')
const loading = ref(false)

function validate(s: typeof state): FormError[] {
  const errors: FormError[] = []
  if (!s.email.trim()) errors.push({ name: 'email', message: 'Enter your email.' })
  if (!s.password) errors.push({ name: 'password', message: 'Enter your password.' })
  return errors
}

async function onSubmit() {
  error.value = ''
  loading.value = true
  try {
    await login(state.email.trim(), state.password)
    await navigateTo(safeRedirect(route.query.redirect))
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthCard title="Log in" description="Welcome back, contestant.">
    <UForm :state="state" :validate="validate" class="space-y-4" @submit="onSubmit">
      <UFormField label="Email" name="email">
        <UInput v-model="state.email" type="email" autocomplete="email" class="w-full" />
      </UFormField>
      <UFormField label="Password" name="password">
        <UInput v-model="state.password" type="password" autocomplete="current-password" class="w-full" />
      </UFormField>
      <UAlert v-if="error" color="error" variant="subtle" :title="error" />
      <UButton type="submit" block size="xl" class="btn-3d" :loading="loading" label="Log in" />
    </UForm>
    <template #footer>
      <p v-if="setupStatus?.email_enabled !== false"><NuxtLink to="/forgot-password">Forgot your password?</NuxtLink></p>
      <p v-else class="reset-off">
        <UIcon name="i-lucide-mail-x" class="align-[-2px]" />
        Password reset is off. Add an email in
        <NuxtLink to="/login" @click.prevent="reopenSetup()">Settings</NuxtLink>.
      </p>
      <p>New here? <NuxtLink to="/register">Create an account</NuxtLink></p>
    </template>
  </AuthCard>
</template>
