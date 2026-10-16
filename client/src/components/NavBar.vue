<script setup>
import useProfileStore from '@/stores/profileStore'
import useCartStore from '@/stores/cartStore'
import { storeToRefs } from 'pinia'
import { useRouter } from 'vue-router'

const profileStore = useProfileStore()
const cart = useCartStore()
const router = useRouter()
const { isAuthenticated, userName, role, totpActive } = storeToRefs(profileStore)

const adminLinks = [
  { path: '/brands', label: 'Бренды' },
  { path: '/categories', label: 'Категории' },
  { path: '/perfumes', label: 'Парфюмы' },
  { path: '/gallery', label: 'Галерея' },
  { path: '/orders', label: 'Заказы' },
  { path: '/order-items', label: 'Позиции' },
]

async function onLogoutButtonClick() {
  try {
    await profileStore.logout()
  } catch {
    // ignore
  }
  await router.replace('/login')
}
</script>

<template>
  <nav class="navbar navbar-expand-lg bg-body-tertiary border-bottom mb-4">
    <div class="container">
      <div class="d-flex align-items-center justify-content-between w-100 d-lg-none">
        <router-link class="navbar-brand fw-semibold m-0" to="/">Парфюмерия</router-link>
        <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#navbarNav">
          <span class="navbar-toggler-icon"></span>
        </button>
      </div>

      <div class="collapse navbar-collapse" id="navbarNav">
        <div class="d-none d-lg-flex align-items-center flex-fill">
          <router-link class="navbar-brand fw-semibold m-0" to="/">Парфюмерия</router-link>
        </div>

        <ul class="navbar-nav justify-content-lg-center align-items-lg-center mx-lg-auto">
          <li class="nav-item">
            <router-link class="nav-link" to="/" exact-active-class="active">Главная</router-link>
          </li>
          <template v-if="isAuthenticated">
            <template v-if="role === 'admin'">
              <li v-for="link in adminLinks" :key="link.path" class="nav-item">
                <router-link class="nav-link" :to="link.path">{{ link.label }}</router-link>
              </li>
              <li class="nav-item">
                <router-link class="nav-link" to="/totp">
                  TOTP<span v-if="totpActive" class="badge text-bg-success ms-1">ON</span>
                </router-link>
              </li>
              <li class="nav-item">
                <a class="nav-link" href="/admin/" target="_blank">Админка</a>
              </li>
            </template>

            <template v-else-if="role === 'client'">
              <li class="nav-item"><router-link class="nav-link" to="/perfumes">Каталог</router-link></li>
              <li class="nav-item">
                <router-link class="nav-link" to="/cart">
                  Корзина<span v-if="cart.count" class="badge text-bg-primary ms-1">{{ cart.count }}</span>
                </router-link>
              </li>
              <li class="nav-item"><router-link class="nav-link" to="/orders">Мои заказы</router-link></li>
            </template>

            <template v-else-if="role === 'manager'">
              <li class="nav-item"><router-link class="nav-link" to="/orders">Заказы</router-link></li>
              <li class="nav-item"><router-link class="nav-link" to="/perfumes">Парфюмы</router-link></li>
              <li class="nav-item"><router-link class="nav-link" to="/gallery">Галерея</router-link></li>
              <li class="nav-item">
                <router-link class="nav-link" to="/totp">
                  TOTP<span v-if="totpActive" class="badge text-bg-success ms-1">ON</span>
                </router-link>
              </li>
            </template>
          </template>
        </ul>

        <div class="d-flex align-items-center justify-content-lg-end gap-2 mt-2 mt-lg-0 flex-fill">
          <template v-if="isAuthenticated">
            <span class="text-muted small text-nowrap">{{ userName }}</span>
            <button class="btn btn-outline-secondary btn-sm" @click="onLogoutButtonClick">Выйти</button>
          </template>
          <template v-else>
            <router-link class="btn btn-primary btn-sm" to="/login">Войти</router-link>
          </template>
        </div>
      </div>
    </div>
  </nav>
</template>
