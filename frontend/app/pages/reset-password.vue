<script setup lang="ts">
import type { FormError } from '@nuxt/ui'

useHead({ title: 'Reset password' })

const route = useRoute()
const { refresh } = useAuth()
const token = computed(() => (typeof route.query.token === 'string' ? route.query.token : ''))

const state = reactive({ password: '', confirm: '' })
const done = ref('')
const error = ref('')
const loading = ref(false)

function validate(s: typeof state): FormError[] {
  const errors: FormError[] = []
  if (s.password.length < 8) errors.push({ name: 'password', message: 'At least 8 characters.' })
  if (s.confirm !== s.password) errors.push({ name: 'confirm', message: "Passwords don't match." })
  return errors
}

async function onSubmit() {
  error.value = ''
  loading.value = true
  try {
    const res = await $fetch<{ message: string }>('/api/auth/reset-password', {
      method: 'POST',
      body: { token: token.value, new_password: state.password },
    })
    done.value = res.message
    await refresh() // a reset signs out every session, including this browser's
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthCard title="Choose a new password">
    <div v-if="!token" class="space-y-4">
      <UAlert color="error" variant="subtle" title="This reset link is missing its token." />
      <UButton to="/forgot-password" block size="xl" class="btn-3d" label="Request a new link" />
    </div>
    <div v-else-if="done" class="space-y-4">
      <UAlert color="success" variant="subtle" :title="done" />
      <UButton to="/login" block size="xl" class="btn-3d" label="Log in" />
    </div>
    <UForm v-else :state="state" :validate="validate" class="space-y-4" @submit="onSubmit">
      <UFormField label="New password" name="password" help="At least 8 characters.">
        <UInput v-model="state.password" type="password" autocomplete="new-password" class="w-full" />
      </UFormField>
      <UFormField label="Confirm new password" name="confirm">
        <UInput v-model="state.confirm" type="password" autocomplete="new-password" class="w-full" />
      </UFormField>
      <UAlert v-if="error" color="error" variant="subtle" :title="error">
        <template #description>
          <NuxtLink to="/forgot-password" class="underline">Request a new link</NuxtLink>
        </template>
      </UAlert>
      <UButton type="submit" block size="xl" class="btn-3d" :loading="loading" label="Reset password" />
    </UForm>
  </AuthCard>
</template>
