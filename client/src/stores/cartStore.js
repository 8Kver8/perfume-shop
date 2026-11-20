import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

export default defineStore('cart', () => {
  const items = ref([])
  const count = computed(() => items.value.reduce((s, i) => s + i.quantity, 0))
  const total = computed(() => items.value.reduce((s, i) => s + Number(i.price) * i.quantity, 0))

  function add(perfume) {
    const stock = Math.floor(Number(perfume.stock_quantity))
    if (stock < 1) return
    const item = items.value.find(row => row.id === perfume.id)
    if (item) {
      item.stock = stock
      changeQuantity(item, 1)
    } else {
      items.value.push({
        id: perfume.id,
        name: perfume.name,
        brand_name: perfume.brand_name || '',
        volume_ml: perfume.volume_ml,
        price: perfume.price,
        stock,
        quantity: 1,
      })
    }
  }

  function changeQuantity(item, change) {
    const quantity = item.quantity + change
    if (quantity <= 0) {
      items.value = items.value.filter(row => row.id !== item.id)
    } else if (quantity <= item.stock || change < 0) {
      item.quantity = quantity
    }
  }

  function clear() {
    items.value = []
  }

  return { items, count, total, add, changeQuantity, clear }
})
