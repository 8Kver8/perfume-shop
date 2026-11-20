<script setup>
import axios from 'axios'
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import useCartStore from '@/stores/cartStore'

const cart = useCartStore()
const router = useRouter()
const deliveryAddress = ref('')
const comment = ref('')
const error = ref('')
const submitting = ref(false)

async function checkout() {
  if (submitting.value || !cart.items.length) return
  submitting.value = true
  error.value = ''
  try {
    await axios.post('/api/orders/checkout/', {
      delivery_address: deliveryAddress.value.trim(),
      comment: comment.value.trim(),
      items: cart.items.map(item => ({ perfume: item.id, quantity: item.quantity })),
    })
    cart.clear()
    await router.push('/orders')
  } catch (requestError) {
    const data = requestError.response?.data
    const message = data?.items || data?.delivery_address?.[0] || data?.detail
    error.value = typeof message === 'string' ? message : 'Не удалось оформить заказ.'
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div class="container my-4">
    <div class="d-flex justify-content-between align-items-center mb-3 pb-2 border-bottom">
      <h1 class="h3 mb-0">Корзина</h1>
    </div>

    <div v-if="!cart.items.length" class="card card-body" style="max-width: 32rem">
      <p class="text-muted mb-3">В корзине пока нет ароматов.</p>
      <div>
        <router-link class="btn btn-primary" to="/perfumes">Перейти в каталог</router-link>
      </div>
    </div>

    <div v-else class="row g-4">
      <div class="col-lg-8">
        <div class="table-responsive">
          <table class="table table-bordered align-middle mb-0">
            <thead class="table-light align-middle text-nowrap">
              <tr>
                <th>Аромат</th>
                <th style="width: 1%">Цена</th>
                <th style="width: 1%">Количество</th>
                <th class="text-end" style="width: 1%">Сумма</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in cart.items" :key="item.id">
                <td>
                  <div class="fw-semibold">{{ item.name }}</div>
                  <div class="small text-muted">{{ item.brand_name }} · {{ item.volume_ml }} мл</div>
                </td>
                <td class="text-nowrap">{{ item.price }} ₽</td>
                <td class="text-nowrap">
                  <div class="d-inline-flex align-items-center gap-2">
                    <button class="btn btn-outline-secondary btn-sm" type="button" :disabled="submitting" @click="cart.changeQuantity(item, -1)">−</button>
                    <span>{{ item.quantity }}</span>
                    <button class="btn btn-outline-secondary btn-sm" type="button" :disabled="submitting || item.quantity >= item.stock" @click="cart.changeQuantity(item, 1)">+</button>
                  </div>
                </td>
                <td class="text-end fw-semibold text-nowrap">{{ (Number(item.price) * item.quantity).toFixed(2) }} ₽</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div class="col-lg-4">
        <form class="card card-body" @submit.prevent.stop="checkout">
          <div class="d-flex justify-content-between align-items-baseline mb-3">
            <span class="text-muted">Итого к оплате</span>
            <strong class="fs-5">{{ cart.total.toFixed(2) }} ₽</strong>
          </div>
          <div class="mb-3">
            <label class="form-label small text-muted" for="addr">Адрес доставки</label>
            <input id="addr" v-model="deliveryAddress" class="form-control" required placeholder="Город, улица, дом, квартира">
          </div>
          <div class="mb-3">
            <label class="form-label small text-muted" for="comm">Комментарий</label>
            <textarea id="comm" v-model="comment" class="form-control" rows="2"></textarea>
          </div>
          <p v-if="error" class="text-danger small">{{ error }}</p>
          <button class="btn btn-primary w-100" :disabled="submitting">Оформить заказ</button>
        </form>
      </div>
    </div>
  </div>
</template>
