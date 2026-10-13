<script setup>
import { computed } from 'vue'
import { storeToRefs } from 'pinia'
import useProfileStore from '@/stores/profileStore'

const { isAuthenticated, userName, role } = storeToRefs(useProfileStore())

const roleName = computed(() => {
  if (role.value === 'admin') return 'Администратор'
  if (role.value === 'manager') return 'Менеджер'
  return 'Клиент'
})
</script>

<template>
  <div class="container my-5" style="max-width: 640px">
    <h1 class="h3 mb-3">Магазин парфюмерии</h1>

    <template v-if="isAuthenticated">
      <p class="text-muted mb-4">
        Вы вошли как <strong>{{ userName }}</strong> ({{ roleName }}). Выберите нужный раздел ниже или в меню сверху.
      </p>

      <div v-if="role === 'admin'" class="list-group">
        <router-link to="/perfumes" class="list-group-item list-group-item-action">Парфюмы</router-link>
        <router-link to="/brands" class="list-group-item list-group-item-action">Бренды</router-link>
        <router-link to="/categories" class="list-group-item list-group-item-action">Категории</router-link>
        <router-link to="/gallery" class="list-group-item list-group-item-action">Галерея</router-link>
        <router-link to="/orders" class="list-group-item list-group-item-action">Заказы</router-link>
        <router-link to="/order-items" class="list-group-item list-group-item-action">Позиции заказов</router-link>
        <router-link to="/totp" class="list-group-item list-group-item-action">TOTP</router-link>
      </div>

      <div v-else-if="role === 'manager'" class="list-group">
        <router-link to="/orders" class="list-group-item list-group-item-action">Заказы в работе</router-link>
        <router-link to="/perfumes" class="list-group-item list-group-item-action">Парфюмы</router-link>
        <router-link to="/gallery" class="list-group-item list-group-item-action">Галерея</router-link>
        <router-link to="/totp" class="list-group-item list-group-item-action">TOTP</router-link>
      </div>

      <div v-else class="list-group">
        <router-link to="/perfumes" class="list-group-item list-group-item-action">Каталог</router-link>
        <router-link to="/cart" class="list-group-item list-group-item-action">Корзина</router-link>
        <router-link to="/orders" class="list-group-item list-group-item-action">Мои заказы</router-link>
      </div>
    </template>

    <template v-else>
      <p class="text-muted mb-4">Для просмотра данных войдите в аккаунт.</p>
      <router-link class="btn btn-primary" to="/login">Войти</router-link>
    </template>
  </div>
</template>
