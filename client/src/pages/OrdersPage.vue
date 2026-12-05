<script setup>
import axios from 'axios'
import { onBeforeMount, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import Pagination from '@/components/Pagination.vue'
import useProfileStore from '@/stores/profileStore'

const { isSuperuser, role } = storeToRefs(useProfileStore())
const statuses = { created: 'Создан', paid: 'Оплачен', shipped: 'Отправлен', delivered: 'Доставлен', cancelled: 'Отменен' }

const orders = ref([])
const users = ref([])
const managers = ref([])
const page = ref(1)
const total = ref(0)
const stats = ref(null)
const loading = ref(false)

const filters = ref({ id: '', status: '', client: '', client_username: '', manager_username: '', perfume_name: '', delivery_address: '', tracking_number: '', comment: '', price_min: '', price_max: '' })
const orderToAdd = ref({ client: null, manager: null, status: 'created', delivery_address: '', tracking_number: '', comment: '' })
const orderToEdit = ref({})

function getFilterParams() {
  const params = {}
  for (const [k, v] of Object.entries(filters.value)) {
    if (v !== '' && v !== null) params[k] = v
  }
  return params
}
function resetFilters() {
  filters.value = { id: '', status: '', client: '', client_username: '', manager_username: '', perfume_name: '', delivery_address: '', tracking_number: '', comment: '', price_min: '', price_max: '' }
}

function showError(err, fallback) {
  const d = err.response?.data
  window.alert(d?.detail || d?.manager?.[0] || d?.non_field_errors?.[0] || fallback)
}

async function fetchOrders(newPage = page.value) {
  page.value = newPage
  loading.value = true
  try {
    const r = await axios.get('/api/orders/', { params: { ...getFilterParams(), page: newPage } })
    orders.value = r.data.results
    total.value = r.data.count
  } catch (err) {
    showError(err, 'Не удалось загрузить заказы.')
  } finally {
    loading.value = false
  }
}

async function fetchStats() {
  if (role.value === 'client') return
  try {
    stats.value = (await axios.get('/api/orders/stats/', { params: getFilterParams() })).data
  } catch {
    stats.value = null
  }
}

async function fetchUsers() {
  if (!isSuperuser.value) return
  try {
    const [uRes, mRes] = await Promise.all([
      axios.get('/api/users/'),
      axios.get('/api/users/', { params: { role: 2 } }),
    ])
    users.value = uRes.data.sort((a, b) => a.username.localeCompare(b.username, 'ru'))
    managers.value = mRes.data.sort((a, b) => a.username.localeCompare(b.username, 'ru'))
  } catch {
    // ignore
  }
}

async function onOrderAdd() {
  try {
    await axios.post('/api/orders/', orderToAdd.value)
  } catch (err) {
    showError(err, 'Не удалось создать заказ.')
    return
  }
  orderToAdd.value = { client: null, manager: null, status: 'created', delivery_address: '', tracking_number: '', comment: '' }
  await fetchOrders(1)
  await fetchStats()
}

function onEditClick(item) { orderToEdit.value = { ...item } }

async function onUpdateOrder() {
  const payload = isSuperuser.value
    ? { client: orderToEdit.value.client, manager: orderToEdit.value.manager, status: orderToEdit.value.status, delivery_address: orderToEdit.value.delivery_address, tracking_number: orderToEdit.value.tracking_number, comment: orderToEdit.value.comment }
    : { status: orderToEdit.value.status, tracking_number: orderToEdit.value.tracking_number, delivery_address: orderToEdit.value.delivery_address, comment: orderToEdit.value.comment }
  try {
    await axios.patch(`/api/orders/${orderToEdit.value.id}/`, payload)
  } catch (err) {
    showError(err, 'Не удалось сохранить изменения.')
    return
  }
  await fetchOrders(page.value)
  await fetchStats()
}

async function onRemoveClick(item) {
  if (!window.confirm(`Удалить заказ #${item.id}?`)) return
  try {
    await axios.delete(`/api/orders/${item.id}/`)
  } catch (err) {
    showError(err, 'Не удалось удалить заказ.')
    return
  }
  if (orders.value.length === 1 && page.value > 1) page.value--
  await fetchOrders(page.value)
  await fetchStats()
}

let filterTimer
watch(filters, () => { clearTimeout(filterTimer); filterTimer = setTimeout(() => { fetchOrders(1); fetchStats() }, 200) }, { deep: true })
onBeforeMount(() => { fetchOrders(); fetchStats(); fetchUsers() })
</script>

<template>
  <div class="container my-4">
    <div class="d-flex justify-content-between align-items-center mb-3 pb-2 border-bottom">
      <h1 class="h3 mb-0">{{ isSuperuser ? 'Заказы' : role === 'manager' ? 'Заказы в работе' : 'Мои заказы' }}</h1>
    </div>

    <div class="row g-4 align-items-start">
      <aside v-if="role !== 'client'" class="col-lg-3">
        <div v-if="stats" class="card card-body mb-3">
          <h6 class="text-uppercase text-muted small mb-2">Сводка</h6>
          <div class="d-flex justify-content-between small py-1 border-bottom"><span>Всего заказов</span><strong>{{ stats.total }}</strong></div>
          <div class="d-flex justify-content-between small py-1 border-bottom"><span>Оплачено</span><strong>{{ stats.paid }}</strong></div>
          <div class="d-flex justify-content-between small py-1 border-bottom"><span>Отправлено</span><strong>{{ stats.shipped }}</strong></div>
          <div class="d-flex justify-content-between small py-1 border-bottom"><span>Доставлено</span><strong>{{ stats.delivered }}</strong></div>
          <div class="d-flex justify-content-between small py-1 border-bottom"><span>Отменено</span><strong>{{ stats.cancelled }}</strong></div>
          <div class="d-flex justify-content-between small py-1"><span>Средний чек</span><strong>{{ stats.average_total ? Math.round(stats.average_total) + ' ₽' : '—' }}</strong></div>
        </div>
        <div class="card card-body mb-3">
          <h6 class="text-uppercase text-muted small mb-2">Фильтры</h6>
          <div class="mb-2"><label class="form-label small text-muted mb-1">№ заказа</label><input v-model="filters.id" type="number" min="1" class="form-control form-control-sm"></div>
          <div class="mb-2"><label class="form-label small text-muted mb-1">Статус</label><select v-model="filters.status" class="form-select form-select-sm"><option value="">Все статусы</option><option v-for="(label, key) in statuses" :key="key" :value="key">{{ label }}</option></select></div>
          <div v-if="isSuperuser" class="mb-2">
            <label class="form-label small text-muted mb-1">Пользователь</label>
            <select v-model="filters.client" class="form-select form-select-sm">
              <option value="">Все пользователи</option>
              <option v-for="u in users" :key="u.id" :value="u.id">{{ u.username }}</option>
            </select>
          </div>
          <div v-else class="mb-2"><label class="form-label small text-muted mb-1">Логин клиента</label><input v-model="filters.client_username" type="text" class="form-control form-control-sm" placeholder="Например: client1"></div>
          <div v-if="isSuperuser" class="mb-2"><label class="form-label small text-muted mb-1">Менеджер</label><input v-model="filters.manager_username" type="text" class="form-control form-control-sm" placeholder="Например: manager1"></div>
          <div class="mb-2"><label class="form-label small text-muted mb-1">Состав (аромат)</label><input v-model="filters.perfume_name" type="text" class="form-control form-control-sm" placeholder="Название парфюма..."></div>
          <div class="mb-2"><label class="form-label small text-muted mb-1">Трек-номер</label><input v-model="filters.tracking_number" type="text" class="form-control form-control-sm"></div>
          <div class="mb-2"><label class="form-label small text-muted mb-1">Адрес доставки</label><input v-model="filters.delivery_address" type="text" class="form-control form-control-sm"></div>
          <div class="mb-2"><label class="form-label small text-muted mb-1">Комментарий</label><input v-model="filters.comment" type="text" class="form-control form-control-sm" placeholder="Поиск по комментарию..."></div>
          <div class="row g-2 mb-3">
            <div class="col-6"><label class="form-label small text-muted mb-1">Сумма от</label><input v-model="filters.price_min" type="number" min="0" class="form-control form-control-sm"></div>
            <div class="col-6"><label class="form-label small text-muted mb-1">Сумма до</label><input v-model="filters.price_max" type="number" min="0" class="form-control form-control-sm"></div>
          </div>
          <button class="btn btn-outline-secondary btn-sm w-100" @click="resetFilters">Сбросить фильтры</button>
        </div>
      </aside>

      <section :class="role !== 'client' ? 'col-lg-9' : 'col-12'">
        <form v-if="isSuperuser" @submit.prevent.stop="onOrderAdd" class="card card-body mb-3">
          <h6 class="text-uppercase text-muted small mb-2">Новый заказ</h6>
          <div class="row g-2 mb-2">
            <div class="col-md-4"><div class="form-floating"><select v-model="orderToAdd.client" class="form-select" id="oClient"><option :value="null">Текущий</option><option v-for="u in users" :key="u.id" :value="u.id">{{ u.username }}</option></select><label for="oClient">Клиент</label></div></div>
            <div class="col-md-4"><div class="form-floating"><select v-model="orderToAdd.manager" class="form-select" id="oMgr"><option :value="null">Не назначен</option><option v-for="m in managers" :key="m.id" :value="m.id">{{ m.username }}</option></select><label for="oMgr">Менеджер</label></div></div>
            <div class="col-md-4"><div class="form-floating"><select v-model="orderToAdd.status" class="form-select" id="oStatus"><option v-for="(label, key) in statuses" :key="key" :value="key">{{ label }}</option></select><label for="oStatus">Статус</label></div></div>
          </div>
          <div class="row g-2 align-items-center">
            <div class="col-md-3"><div class="form-floating"><input v-model="orderToAdd.tracking_number" type="text" class="form-control" id="oTrack" placeholder="Трек"><label for="oTrack">Трек-номер</label></div></div>
            <div class="col-md-4"><div class="form-floating"><input v-model="orderToAdd.delivery_address" type="text" class="form-control" id="oAddr" placeholder="Адрес"><label for="oAddr">Адрес доставки</label></div></div>
            <div class="col-md-3"><div class="form-floating"><input v-model="orderToAdd.comment" type="text" class="form-control" id="oComm" placeholder="Комментарий"><label for="oComm">Комментарий</label></div></div>
            <div class="col-md-2"><button class="btn btn-primary w-100 py-3">Создать</button></div>
          </div>
        </form>

        <div class="table-responsive">
          <table class="table table-hover table-bordered align-middle mb-0">
            <thead class="table-light align-middle text-nowrap">
              <tr>
                <th style="width: 1%">№</th>
                <th v-if="role !== 'client'">Клиент</th>
                <th>Доставка и трек</th>
                <th>Состав</th>
                <th style="width: 1%">Сумма</th>
                <th style="width: 1%">Статус</th>
                <th v-if="role !== 'client'" class="text-end" style="width: 1%">Действия</th>
              </tr>
            </thead>
            <tbody :class="{ 'opacity-50': loading }">
              <tr v-if="loading && !orders.length"><td :colspan="role !== 'client' ? 7 : 5" class="text-muted py-3">Загрузка...</td></tr>
              <tr v-else-if="!orders.length"><td :colspan="role !== 'client' ? 7 : 5" class="text-center text-muted py-4">Заказы не найдены.</td></tr>
              <tr v-for="item in orders" :key="item.id">
                <td class="fw-semibold text-nowrap">#{{ item.id }}</td>
                <td v-if="role !== 'client'">
                  <div class="fw-semibold">{{ item.client_username || '—' }}</div>
                  <div v-if="item.client_phone" class="small text-muted text-nowrap">{{ item.client_phone }}</div>
                  <div v-if="isSuperuser && item.manager_username" class="small text-muted">Менеджер: {{ item.manager_username }}</div>
                </td>
                <td class="small">
                  <div>{{ item.delivery_address || '—' }}</div>
                  <div v-if="item.tracking_number" class="text-muted">Трек: {{ item.tracking_number }}</div>
                  <div v-if="item.comment" class="text-muted">{{ item.comment }}</div>
                </td>
                <td class="small">
                  <details v-if="item.order_lines && item.order_lines.length">
                    <summary>Позиций: {{ item.order_lines.length }}</summary>
                    <ul class="mb-0 mt-1 ps-3"><li v-for="line in item.order_lines" :key="line.id">{{ line.perfume_name }} × {{ line.quantity }} ({{ line.price_at_purchase }} ₽)</li></ul>
                  </details>
                  <span v-else class="text-muted">—</span>
                </td>
                <td class="fw-semibold text-nowrap">{{ item.total_price }} ₽</td>
                <td class="text-nowrap">{{ statuses[item.status] || item.status }}</td>
                <td v-if="role !== 'client'" class="text-end text-nowrap">
                  <div class="d-inline-flex gap-1">
                    <button class="btn btn-success btn-sm" @click="onEditClick(item)" data-bs-toggle="modal" data-bs-target="#editOrderModal"><i class="bi bi-pen-fill"></i></button>
                    <button v-if="isSuperuser" class="btn btn-danger btn-sm" @click="onRemoveClick(item)"><i class="bi bi-x"></i></button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <Pagination :page="page" :total="total" @change="fetchOrders" />
      </section>
    </div>

    <div v-if="role !== 'client'" class="modal fade" id="editOrderModal" tabindex="-1">
      <div class="modal-dialog"><div class="modal-content">
        <div class="modal-header"><h5 class="modal-title">Заказ #{{ orderToEdit.id }}</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>
        <div class="modal-body">
          <div v-if="isSuperuser" class="mb-3"><label class="form-label small text-muted">Клиент</label><select v-model="orderToEdit.client" class="form-select"><option v-for="u in users" :key="u.id" :value="u.id">{{ u.username }}</option></select></div>
          <div v-if="isSuperuser" class="mb-3"><label class="form-label small text-muted">Менеджер</label><select v-model="orderToEdit.manager" class="form-select"><option :value="null">Не назначен</option><option v-for="m in managers" :key="m.id" :value="m.id">{{ m.username }}</option></select></div>
          <div class="mb-3"><label class="form-label small text-muted">Статус</label><select v-model="orderToEdit.status" class="form-select"><option v-for="(label, key) in statuses" :key="key" :value="key">{{ label }}</option></select></div>
          <div class="mb-3"><label class="form-label small text-muted">Трек-номер</label><input v-model="orderToEdit.tracking_number" type="text" class="form-control"></div>
          <div class="mb-3"><label class="form-label small text-muted">Адрес доставки</label><input v-model="orderToEdit.delivery_address" type="text" class="form-control"></div>
          <div class="mb-3"><label class="form-label small text-muted">Комментарий</label><textarea v-model="orderToEdit.comment" class="form-control" rows="2"></textarea></div>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Закрыть</button>
          <button type="button" class="btn btn-primary" data-bs-dismiss="modal" @click="onUpdateOrder">Сохранить</button>
        </div>
      </div></div>
    </div>
  </div>
</template>
