<script setup>
import axios from 'axios'
import { onBeforeMount, ref, watch } from 'vue'
import Pagination from '@/components/Pagination.vue'

const items = ref([])
const orders = ref([])
const perfumes = ref([])
const page = ref(1)
const total = ref(0)
const stats = ref(null)
const loading = ref(false)

const filters = ref({ client_username: '', order: '', perfume_name: '', quantity_min: '', quantity_max: '', price_min: '', price_max: '' })
const toAdd = ref({ order: '', perfume: '', quantity: 1, price_at_purchase: '' })
const toEdit = ref({})

let perfumeSearchTimer
let orderSearchTimer
function searchPerfumes(q) {
  clearTimeout(perfumeSearchTimer)
  perfumeSearchTimer = setTimeout(async () => {
    try {
      perfumes.value = (await axios.get('/api/perfumes/options/', { params: q ? { q } : {} })).data
    } catch {}
  }, 200)
}
function searchOrders(q) {
  clearTimeout(orderSearchTimer)
  orderSearchTimer = setTimeout(async () => {
    try {
      orders.value = (await axios.get('/api/orders/options/', { params: q ? { q } : {} })).data
    } catch {}
  }, 200)
}

function onAddPerfumeInput() {
  const found = perfumes.value.find(p => String(p.id) === String(toAdd.value.perfume))
  if (found) toAdd.value.price_at_purchase = found.price
  else searchPerfumes(toAdd.value.perfume)
}

function onEditPerfumeInput() {
  const found = perfumes.value.find(p => String(p.id) === String(toEdit.value.perfume))
  if (found) toEdit.value.price_at_purchase = found.price
  else searchPerfumes(toEdit.value.perfume)
}

function getFilterParams() {
  const params = {}
  for (const [k, v] of Object.entries(filters.value)) {
    if (v !== '' && v !== null) params[k] = v
  }
  return params
}
function resetFilters() {
  filters.value = { client_username: '', order: '', perfume_name: '', quantity_min: '', quantity_max: '', price_min: '', price_max: '' }
}

function showError(err, fallback) {
  const d = err.response?.data
  window.alert(d?.perfume?.[0] || d?.order?.[0] || d?.quantity?.[0] || d?.detail || fallback)
}

async function fetchItems(newPage = page.value) {
  page.value = newPage
  loading.value = true
  try {
    const r = await axios.get('/api/order-items/', { params: { ...getFilterParams(), page: newPage } })
    items.value = r.data.results
    total.value = r.data.count
  } catch (err) {
    showError(err, 'Не удалось загрузить позиции.')
  } finally {
    loading.value = false
  }
}

async function fetchStats() {
  try {
    stats.value = (await axios.get('/api/order-items/stats/', { params: getFilterParams() })).data
  } catch {
    stats.value = null
  }
}

async function fetchOptions() {
  try {
    const [ordRes, perfRes] = await Promise.all([
      axios.get('/api/orders/options/'),
      axios.get('/api/perfumes/options/'),
    ])
    orders.value = ordRes.data
    perfumes.value = perfRes.data
  } catch {
    // ignore
  }
}

async function onAddItem() {
  try {
    await axios.post('/api/order-items/', {
      order: toAdd.value.order,
      perfume: toAdd.value.perfume,
      quantity: toAdd.value.quantity,
      price_at_purchase: toAdd.value.price_at_purchase,
    })
  } catch (err) {
    showError(err, 'Не удалось добавить позицию.')
    return
  }
  toAdd.value = { order: '', perfume: '', quantity: 1, price_at_purchase: '' }
  await fetchItems(1)
  await fetchStats()
}

function onEditClick(item) { toEdit.value = { ...item } }

async function onUpdateItem() {
  try {
    await axios.patch(`/api/order-items/${toEdit.value.id}/`, {
      order: toEdit.value.order,
      perfume: toEdit.value.perfume,
      quantity: toEdit.value.quantity,
      price_at_purchase: toEdit.value.price_at_purchase,
    })
  } catch (err) {
    showError(err, 'Ошибка сохранения.')
    return
  }
  await fetchItems(page.value)
  await fetchStats()
}

async function onRemoveClick(item) {
  if (!window.confirm(`Удалить позицию «${item.perfume_name}» из заказа #${item.order}?`)) return
  try {
    await axios.delete(`/api/order-items/${item.id}/`)
  } catch (err) {
    showError(err, 'Не удалось удалить позицию.')
    return
  }
  if (items.value.length === 1 && page.value > 1) page.value--
  await fetchItems(page.value)
  await fetchStats()
}

let filterTimer
watch(filters, () => { clearTimeout(filterTimer); filterTimer = setTimeout(() => { fetchItems(1); fetchStats() }, 200) }, { deep: true })
onBeforeMount(() => { fetchOptions(); fetchItems(); fetchStats() })
</script>

<template>
  <div class="container my-4">
    <div class="d-flex justify-content-between align-items-center mb-3 pb-2 border-bottom">
      <h1 class="h3 mb-0">Позиции заказов</h1>
    </div>

    <datalist id="oiPerfumesList">
      <option v-for="p in perfumes" :key="p.id" :value="p.id">{{ p.name }}</option>
    </datalist>
    <datalist id="oiOrdersList">
      <option v-for="o in orders" :key="o.id" :value="o.id">Заказ #{{ o.id }}</option>
    </datalist>

    <div class="row g-4 align-items-start">
      <aside class="col-lg-3">
        <div v-if="stats" class="card card-body mb-3">
          <h6 class="text-uppercase text-muted small mb-2">Сводка</h6>
          <div class="d-flex justify-content-between small py-1 border-bottom"><span>Позиций</span><strong>{{ stats.total }}</strong></div>
          <div class="d-flex justify-content-between small py-1"><span>Всего флаконов</span><strong>{{ stats.total_quantity }}</strong></div>
        </div>
        <div class="card card-body mb-3">
          <h6 class="text-uppercase text-muted small mb-2">Фильтры</h6>
          <div class="mb-2"><label class="form-label small text-muted mb-1">Логин клиента</label><input v-model="filters.client_username" type="text" class="form-control form-control-sm" placeholder="Например: client1"></div>
          <div class="mb-2"><label class="form-label small text-muted mb-1">№ заказа</label><input v-model="filters.order" type="number" min="1" class="form-control form-control-sm"></div>
          <div class="mb-2"><label class="form-label small text-muted mb-1">Парфюм</label><input v-model="filters.perfume_name" type="text" class="form-control form-control-sm" placeholder="Название..."></div>
          <div class="row g-2 mb-2">
            <div class="col-6"><label class="form-label small text-muted mb-1">Кол-во от</label><input v-model="filters.quantity_min" type="number" min="1" class="form-control form-control-sm"></div>
            <div class="col-6"><label class="form-label small text-muted mb-1">Кол-во до</label><input v-model="filters.quantity_max" type="number" min="1" class="form-control form-control-sm"></div>
          </div>
          <div class="row g-2 mb-3">
            <div class="col-6"><label class="form-label small text-muted mb-1">Цена от</label><input v-model="filters.price_min" type="number" min="0" class="form-control form-control-sm"></div>
            <div class="col-6"><label class="form-label small text-muted mb-1">Цена до</label><input v-model="filters.price_max" type="number" min="0" class="form-control form-control-sm"></div>
          </div>
          <button class="btn btn-outline-secondary btn-sm w-100" @click="resetFilters">Сбросить фильтры</button>
        </div>
      </aside>

      <section class="col-lg-9">
        <form @submit.prevent.stop="onAddItem" class="card card-body mb-3">
          <h6 class="text-uppercase text-muted small mb-2">Новая позиция</h6>
          <div class="row g-2 mb-2">
            <div class="col-md-8">
              <div class="form-floating">
                <input v-model="toAdd.perfume" @input="onAddPerfumeInput" type="text" list="oiPerfumesList" class="form-control" id="oiPerfume" placeholder="ID или название" autocomplete="off" required>
                <label for="oiPerfume">Парфюм (выберите ID из списка)</label>
              </div>
            </div>
            <div class="col-md-4">
              <div class="form-floating">
                <input v-model.number="toAdd.order" @input="searchOrders(toAdd.order)" type="number" min="1" list="oiOrdersList" class="form-control" id="oiOrder" placeholder="№ заказа" autocomplete="off" required>
                <label for="oiOrder">№ заказа</label>
              </div>
            </div>
          </div>
          <div class="row g-2 align-items-center">
            <div class="col-md-4">
              <div class="form-floating">
                <input v-model="toAdd.quantity" type="number" min="1" class="form-control" id="oiQty" placeholder="Количество" required>
                <label for="oiQty">Количество, шт.</label>
              </div>
            </div>
            <div class="col-md-5">
              <div class="form-floating">
                <input v-model="toAdd.price_at_purchase" type="number" step="0.01" min="0" class="form-control" id="oiPrice" placeholder="Цена" required>
                <label for="oiPrice">Цена за шт., ₽</label>
              </div>
            </div>
            <div class="col-md-3">
              <button class="btn btn-primary w-100 py-3">Добавить</button>
            </div>
          </div>
        </form>

        <div class="table-responsive">
          <table class="table table-hover table-bordered align-middle mb-0">
            <thead class="table-light align-middle text-nowrap">
              <tr>
                <th style="width: 1%">Заказ</th>
                <th>Парфюм</th>
                <th style="width: 1%">Кол-во</th>
                <th style="width: 1%">Цена</th>
                <th class="text-end" style="width: 1%">Действия</th>
              </tr>
            </thead>
            <tbody :class="{ 'opacity-50': loading }">
              <tr v-if="loading && !items.length"><td colspan="5" class="text-muted py-3">Загрузка...</td></tr>
              <tr v-else-if="!items.length"><td colspan="5" class="text-center text-muted py-4">Позиции не найдены.</td></tr>
              <tr v-for="item in items" :key="item.id">
                <td class="text-nowrap">
                  <div class="fw-semibold">#{{ item.order }}</div>
                  <div v-if="item.client_username" class="small text-muted">{{ item.client_username }}</div>
                </td>
                <td class="fw-semibold">{{ item.perfume_name || ('Парфюм #' + item.perfume) }}</td>
                <td class="text-nowrap">{{ item.quantity }} шт.</td>
                <td class="fw-semibold text-nowrap">{{ item.price_at_purchase }} ₽</td>
                <td class="text-end text-nowrap">
                  <div class="d-inline-flex gap-1">
                    <button class="btn btn-success btn-sm" @click="onEditClick(item)" data-bs-toggle="modal" data-bs-target="#editOrderItemModal"><i class="bi bi-pen-fill"></i></button>
                    <button class="btn btn-danger btn-sm" @click="onRemoveClick(item)"><i class="bi bi-x"></i></button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <Pagination :page="page" :total="total" @change="fetchItems" />
      </section>
    </div>

    <div class="modal fade" id="editOrderItemModal" tabindex="-1">
      <div class="modal-dialog"><div class="modal-content">
        <div class="modal-header"><h5 class="modal-title">Редактировать позицию</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>
        <div class="modal-body">
          <div class="mb-3">
            <label class="form-label small text-muted">№ заказа</label>
            <input v-model.number="toEdit.order" @input="searchOrders(toEdit.order)" type="number" min="1" list="oiOrdersList" class="form-control" autocomplete="off">
          </div>
          <div class="mb-3">
            <label class="form-label small text-muted">Парфюм (ID)</label>
            <input v-model="toEdit.perfume" @input="onEditPerfumeInput" type="text" list="oiPerfumesList" class="form-control" autocomplete="off">
          </div>
          <div class="row g-2">
            <div class="col-6"><label class="form-label small text-muted">Количество</label><input v-model="toEdit.quantity" type="number" min="1" class="form-control"></div>
            <div class="col-6"><label class="form-label small text-muted">Цена, ₽</label><input v-model="toEdit.price_at_purchase" type="number" step="0.01" min="0" class="form-control"></div>
          </div>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Закрыть</button>
          <button type="button" class="btn btn-primary" data-bs-dismiss="modal" @click="onUpdateItem">Сохранить</button>
        </div>
      </div></div>
    </div>
  </div>
</template>
