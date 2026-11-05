<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import useProfileStore from '@/stores/profileStore'

const profileStore = useProfileStore()
const router = useRouter()
const username = ref('')
const password = ref('')
const error = ref('')

async function onLoginClick() {
  error.value = ''
  try {
    await profileStore.login(username.value, password.value)
    await router.replace(profileStore.homePage)
  } catch {
    error.value = 'Не удалось войти. Проверьте логин и пароль.'
  }
}
</script>

<template>
  <div class="container py-5">
    <form class="card card-body mx-auto" style="max-width: 360px" @submit.prevent.stop="onLoginClick">
      <h1 class="h4 mb-3">Вход</h1>
      <div class="mb-3">
        <label class="form-label">Логин</label>
        <input v-model="username" required type="text" class="form-control">
      </div>
      <div class="mb-3">
        <label class="form-label">Пароль</label>
        <input v-model="password" required type="password" class="form-control">
      </div>
      <button class="btn btn-primary w-100">Войти</button>
      <p v-if="error" class="text-danger small mt-2 mb-0">{{ error }}</p>
    </form>
  </div>
</template>
