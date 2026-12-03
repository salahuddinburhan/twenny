<script setup lang="ts">
import type { FormError } from '@nuxt/ui'

useHead({ title: 'Forgot password' })

const { status: setupStatus, reopen: reopenSetup } = useSetup()

const state = reactive({ email: '' })
const sent = ref('')
const error = ref('')
const loading = ref(false)

function validate(s: typeof state): FormError[] {
  return /^\S+@\S+\.\S+$/.test(s.email.trim()) ? [] : [{ name: 'email', message: 'Enter a valid email.' }]
}

async function onSubmit() {
  error.value = ''
  loading.value = true
  try {
    const res = await $fetch<{ message: string }>('/api/auth/forgot-password', {
      method: 'POST',
      body: { email: state.email.trim() },
    })
    sent.value = res.message
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthCard title="Forgot your password?" description="Enter your email and we'll send you a reset link.">
    <UAlert
      v-if="setupStatus && !setupStatus.email_enabled"
      color="warning"
      variant="subtle"
      icon="i-lucide-mail-x"
      title="Password reset is off."
      description="No email is set up for this game, so reset links can't be sent. Add an email in Settings."
      :actions="[{ label: 'Open Settings', color: 'warning', variant: 'solid', onClick: () => reopenSetup() }]"
    />
    <UAlert v-else-if="sent" color="success" variant="subtle" title="Check your email" :description="sent" />
    <UForm v-else :state="state" :validate="validate" class="space-y-4" @submit="onSubmit">
      <UFormField label="Email" name="email">
        <UInput v-model="state.email" type="email" autocomplete="email" class="w-full" />
      </UFormField>
      <UAlert v-if="error" color="error" variant="subtle" :title="error" />
      <UButton type="submit" block size="xl" class="btn-3d" :loading="loading" label="Send reset link" />
    </UForm>
    <template #footer>
      <p><NuxtLink to="/login">Back to log in</NuxtLink></p>
    </template>
  </AuthCard>
</template>
