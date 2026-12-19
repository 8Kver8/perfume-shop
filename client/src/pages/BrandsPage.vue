<script setup>
import axios from 'axios'
import { onBeforeMount, ref, watch } from 'vue'
import Pagination from '@/components/Pagination.vue'

const brands = ref([])
const page = ref(1)
const total = ref(0)
const stats = ref(null)
const loading = ref(false)

const filters = ref({ name: '', country: '' })
const brandToAdd = ref({ name: '', country: '' })
const brandToEdit = ref({})

const addLogoRef = ref()
const addLogoPreview = ref(null)
const editLogoRef = ref()
const editLogoPreview = ref(null)
const activeImageUrl = ref(null)

function getFilterParams() {
  const params = {}
  if (filters.value.name) params.name = filters.value.name
  if (filters.value.country) params.country = filters.value.country
  return params
}

function resetFilters() { filters.value = { name: '', country: '' } }
function onAddLogoChange() { const f = addLogoRef.value?.files?.[0]; addLogoPreview.value = f ? URL.createObjectURL(f) : null }
function onEditLogoChange() { const f = editLogoRef.value?.files?.[0]; editLogoPreview.value = f ? URL.createObjectURL(f) : null }

function showError(err, fallback) {
  const d = err.response?.data
  window.alert(d?.name?.[0] || d?.logo?.[0] || d?.detail || fallback)
}

async function fetchBrands(newPage = page.value) {
  page.value = newPage
  loading.value = true
  try {
    const r = await axios.get('/api/brands/', { params: { ...getFilterParams(), page: newPage } })
    brands.value = r.data.results
    total.value = r.data.count
  } catch (err) {
    showError(err, 'Не удалось загрузить бренды.')
  } finally {
    loading.value = false
  }
}

async function fetchStats() {
  try {
    stats.value = (await axios.get('/api/brands/stats/', { params: getFilterParams() })).data
  } catch {
    stats.value = null
  }
}

async function onBrandAdd() {
  const fd = new FormData()
  fd.set('name', brandToAdd.value.name)
  fd.set('country', brandToAdd.value.country)
  if (addLogoRef.value?.files?.[0]) fd.append('logo', addLogoRef.value.files[0])
  try {
    await axios.post('/api/brands/', fd)
  } catch (err) {
    showError(err, 'Не удалось добавить бренд.')
    return
  }
  brandToAdd.value = { name: '', country: '' }
  if (addLogoRef.value) addLogoRef.value.value = ''
  addLogoPreview.value = null
  await fetchBrands(1)
  await fetchStats()
}

function onBrandEditClick(item) {
  brandToEdit.value = { ...item }
  if (editLogoRef.value) editLogoRef.value.value = ''
  editLogoPreview.value = null
}

async function onUpdateBrand() {
  const fd = new FormData()
  fd.set('name', brandToEdit.value.name)
  fd.set('country', brandToEdit.value.country)
  if (editLogoRef.value?.files?.[0]) fd.append('logo', editLogoRef.value.files[0])
  try {
    await axios.patch(`/api/brands/${brandToEdit.value.id}/`, fd)
  } catch (err) {
    showError(err, 'Ошибка сохранения.')
    return
  }
  await fetchBrands(page.value)
  await fetchStats()
}

async function onRemoveClick(item) {
  if (!window.confirm(`Удалить бренд «${item.name}»? Связанные парфюмы тоже будут удалены.`)) return
  try {
    await axios.delete(`/api/brands/${item.id}/`)
  } catch (err) {
    showError(err, 'Не удалось удалить бренд.')
    return
  }
  if (brands.value.length === 1 && page.value > 1) page.value--
  await fetchBrands(page.value)
  await fetchStats()
}

let filterTimer
watch(filters, () => { clearTimeout(filterTimer); filterTimer = setTimeout(() => { fetchBrands(1); fetchStats() }, 200) }, { deep: true })
onBeforeMount(() => { fetchBrands(); fetchStats() })
</script>

<template>
  <div class="container my-4">
    <div class="d-flex justify-content-between align-items-center mb-3 pb-2 border-bottom">
      <h1 class="h3 mb-0">Бренды</h1>
    </div>

    <div class="row g-4 align-items-start">
      <aside class="col-lg-3">
        <div v-if="stats" class="card card-body mb-3">
          <h6 class="text-uppercase text-muted small mb-2">Сводка</h6>
          <div class="d-flex justify-content-between small py-1 border-bottom"><span>Всего брендов</span><strong>{{ stats.total }}</strong></div>
          <div class="d-flex justify-content-between small py-1"><span>С логотипом</span><strong>{{ stats.with_logo }}</strong></div>
        </div>
        <div class="card card-body mb-3">
          <h6 class="text-uppercase text-muted small mb-2">Фильтры</h6>
          <div class="mb-2">
            <label class="form-label small text-muted mb-1">Название</label>
            <input v-model="filters.name" type="text" class="form-control form-control-sm" placeholder="Например: Hermes">
          </div>
          <div class="mb-3">
            <label class="form-label small text-muted mb-1">Страна</label>
            <input v-model="filters.country" type="text" class="form-control form-control-sm" placeholder="Например: Франция">
          </div>
          <button class="btn btn-outline-secondary btn-sm w-100" @click="resetFilters">Сбросить фильтры</button>
        </div>
      </aside>

      <section class="col-lg-9">
        <form @submit.prevent.stop="onBrandAdd" class="card card-body mb-3">
          <h6 class="text-uppercase text-muted small mb-2">Новый бренд</h6>
          <div class="row g-2 align-items-center">
            <div class="col-md-4"><div class="form-floating"><input v-model="brandToAdd.name" type="text" class="form-control" id="bName" placeholder="Название" required><label for="bName">Название</label></div></div>
            <div class="col-md-3"><div class="form-floating"><input v-model="brandToAdd.country" type="text" class="form-control" id="bCountry" placeholder="Страна" required><label for="bCountry">Страна</label></div></div>
            <div class="col-md-5"><input ref="addLogoRef" type="file" accept="image/*" class="form-control" @change="onAddLogoChange"></div>
            <div v-if="addLogoPreview" class="col-auto mt-2"><img :src="addLogoPreview" class="rounded border" style="max-height: 60px; cursor: pointer" @click="activeImageUrl = addLogoPreview" data-bs-toggle="modal" data-bs-target="#brandZoomModal"></div>
            <div class="col-12 mt-2 d-flex justify-content-end"><button class="btn btn-primary btn-sm px-4">Сохранить бренд</button></div>
          </div>
        </form>

        <div class="table-responsive">
          <table class="table table-hover table-bordered align-middle mb-0">
            <thead class="table-light align-middle text-nowrap">
              <tr>
                <th class="text-center" style="width: 1%">Лого</th>
                <th>Название</th>
                <th>Страна</th>
                <th class="text-end" style="width: 1%">Действия</th>
              </tr>
            </thead>
            <tbody :class="{ 'opacity-50': loading }">
              <tr v-if="loading && !brands.length"><td colspan="4" class="text-muted py-3">Загрузка...</td></tr>
              <tr v-else-if="!brands.length"><td colspan="4" class="text-center text-muted py-4">Бренды не найдены.</td></tr>
              <tr v-for="item in brands" :key="item.id">
                <td class="text-center">
                  <img v-if="item.logo" :src="item.logo" loading="lazy" class="rounded border" style="width: 56px; height: 42px; object-fit: cover; cursor: pointer" @click="activeImageUrl = item.logo" data-bs-toggle="modal" data-bs-target="#brandZoomModal">
                  <span v-else class="text-muted small">—</span>
                </td>
                <td class="fw-semibold">{{ item.name }}</td>
                <td class="text-muted">{{ item.country || '—' }}</td>
                <td class="text-end text-nowrap">
                  <div class="d-inline-flex gap-1">
                    <button class="btn btn-success btn-sm" @click="onBrandEditClick(item)" data-bs-toggle="modal" data-bs-target="#editBrandModal"><i class="bi bi-pen-fill"></i></button>
                    <button class="btn btn-danger btn-sm" @click="onRemoveClick(item)"><i class="bi bi-x"></i></button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <Pagination :page="page" :total="total" @change="fetchBrands" />
      </section>
    </div>

    <div class="modal fade" id="editBrandModal" tabindex="-1">
      <div class="modal-dialog"><div class="modal-content">
        <div class="modal-header"><h5 class="modal-title">Редактировать бренд</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>
        <div class="modal-body">
          <div class="form-floating mb-3"><input v-model="brandToEdit.name" type="text" class="form-control" id="ebName" placeholder="Название"><label for="ebName">Название</label></div>
          <div class="form-floating mb-3"><input v-model="brandToEdit.country" type="text" class="form-control" id="ebCountry" placeholder="Страна"><label for="ebCountry">Страна</label></div>
          <div class="mb-3"><label class="form-label small text-muted">Заменить логотип</label><input ref="editLogoRef" type="file" accept="image/*" class="form-control" @change="onEditLogoChange"></div>
          <img v-if="editLogoPreview || brandToEdit.logo" :src="editLogoPreview || brandToEdit.logo" class="rounded border" style="max-height: 90px">
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Закрыть</button>
          <button type="button" class="btn btn-primary" data-bs-dismiss="modal" @click="onUpdateBrand">Сохранить</button>
        </div>
      </div></div>
    </div>

    <div class="modal fade" id="brandZoomModal" tabindex="-1">
      <div class="modal-dialog modal-dialog-centered modal-lg"><div class="modal-content">
        <div class="modal-header"><h5 class="modal-title">Просмотр изображения</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>
        <div class="modal-body text-center"><img v-if="activeImageUrl" :src="activeImageUrl" class="img-fluid rounded" style="max-height: 75vh"></div>
      </div></div>
    </div>
  </div>
</template>
