<script setup>
import axios from 'axios'
import { ref } from 'vue'
import QrcodeVue from 'qrcode.vue'
import { storeToRefs } from 'pinia'
import useProfileStore from '@/stores/profileStore'

const profileStore = useProfileStore()
const { totpActive } = storeToRefs(profileStore)

const totpUrl = ref('')
const key = ref('')
const status = ref('')

async function onGenerateClick() {
  try {
    const r = await axios.post('/api/profile/refresh-totp/')
    totpUrl.value = r.data.url
    status.value = ''
    await profileStore.fetchMe()
  } catch (err) {
    status.value = err.response?.data?.detail || 'Не удалось сгенерировать QR-код.'
  }
}

async function checkKey() {
  try {
    const r = await axios.post('/api/profile/validate-totp/', { key: key.value })
    status.value = r.data.status === 'ok'
      ? 'Код подтверждён! Изменение данных разблокировано на 60 секунд.'
      : 'Неверный код. Попробуйте ещё раз.'
    await profileStore.fetchMe()
  } catch (err) {
    status.value = err.response?.data?.detail || 'Ошибка проверки кода.'
  }
}
</script>

<template>
  <div class="container py-4">
    <div class="card card-body mx-auto text-center d-flex flex-column align-items-center gap-3" style="max-width: 28rem">
      <h1 class="h4 mb-0">Двухфакторная защита (TOTP)</h1>
      <span class="badge" :class="totpActive ? 'text-bg-success' : 'text-bg-secondary'">
        {{ totpActive ? '2FA активна' : '2FA не подтверждена' }}
      </span>
      <button type="button" class="btn btn-primary" @click="onGenerateClick">Сгенерировать QR-код</button>
      <QrcodeVue v-if="totpUrl" :size="220" :value="totpUrl" />
      <form class="w-100" @submit.prevent.stop="checkKey">
        <label class="form-label small text-muted">6-значный код из приложения-аутентификатора</label>
        <div class="d-flex justify-content-center gap-2">
          <input class="form-control" style="max-width: 10rem" type="text" v-model="key" required>
          <button class="btn btn-success">Проверить</button>
        </div>
      </form>
      <p v-if="status" class="mb-0 small fw-semibold">{{ status }}</p>
    </div>
  </div>
</template>
