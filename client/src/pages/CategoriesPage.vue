<script setup>
import axios from 'axios'
import { onBeforeMount, ref, watch } from 'vue'
import Pagination from '@/components/Pagination.vue'

const categories = ref([])
const page = ref(1)
const total = ref(0)
const stats = ref(null)
const loading = ref(false)

const filters = ref({ name: '', description: '' })
const catToAdd = ref({ name: '', description: '' })
const catToEdit = ref({})

const addPicRef = ref()
const addPicPreview = ref(null)
const editPicRef = ref()
const editPicPreview = ref(null)
const activeImageUrl = ref(null)

function getFilterParams() {
  const params = {}
  if (filters.value.name) params.name = filters.value.name
  if (filters.value.description) params.description = filters.value.description
  return params
}

function resetFilters() { filters.value = { name: '', description: '' } }
function onAddPicChange() { const f = addPicRef.value?.files?.[0]; addPicPreview.value = f ? URL.createObjectURL(f) : null }
function onEditPicChange() { const f = editPicRef.value?.files?.[0]; editPicPreview.value = f ? URL.createObjectURL(f) : null }

function showError(err, fallback) {
  const d = err.response?.data
  window.alert(d?.name?.[0] || d?.picture?.[0] || d?.detail || fallback)
}

async function fetchCategories(newPage = page.value) {
  page.value = newPage
  loading.value = true
  try {
    const r = await axios.get('/api/categories/', { params: { ...getFilterParams(), page: newPage } })
    categories.value = r.data.results
    total.value = r.data.count
  } catch (err) {
    showError(err, 'Не удалось загрузить категории.')
  } finally {
    loading.value = false
  }
}

async function fetchStats() {
  try {
    stats.value = (await axios.get('/api/categories/stats/', { params: getFilterParams() })).data
  } catch {
    stats.value = null
  }
}

async function onCategoryAdd() {
  const fd = new FormData()
  fd.set('name', catToAdd.value.name)
  fd.set('description', catToAdd.value.description)
  if (addPicRef.value?.files?.[0]) fd.append('picture', addPicRef.value.files[0])
  try {
    await axios.post('/api/categories/', fd)
  } catch (err) {
    showError(err, 'Не удалось добавить категорию.')
    return
  }
  catToAdd.value = { name: '', description: '' }
  if (addPicRef.value) addPicRef.value.value = ''
  addPicPreview.value = null
  await fetchCategories(1)
  await fetchStats()
}

function onEditClick(item) {
  catToEdit.value = { ...item }
  if (editPicRef.value) editPicRef.value.value = ''
  editPicPreview.value = null
}

async function onUpdateCategory() {
  const fd = new FormData()
  fd.set('name', catToEdit.value.name)
  fd.set('description', catToEdit.value.description || '')
  if (editPicRef.value?.files?.[0]) fd.append('picture', editPicRef.value.files[0])
  try {
    await axios.patch(`/api/categories/${catToEdit.value.id}/`, fd)
  } catch (err) {
    showError(err, 'Ошибка сохранения.')
    return
  }
  await fetchCategories(page.value)
  await fetchStats()
}

async function onRemoveClick(item) {
  if (!window.confirm(`Удалить категорию «${item.name}»?`)) return
  try {
    await axios.delete(`/api/categories/${item.id}/`)
  } catch (err) {
    showError(err, 'Не удалось удалить категорию.')
    return
  }
  if (categories.value.length === 1 && page.value > 1) page.value--
  await fetchCategories(page.value)
  await fetchStats()
}

let filterTimer
watch(filters, () => { clearTimeout(filterTimer); filterTimer = setTimeout(() => { fetchCategories(1); fetchStats() }, 200) }, { deep: true })
onBeforeMount(() => { fetchCategories(); fetchStats() })
</script>

<template>
  <div class="container my-4">
    <div class="d-flex justify-content-between align-items-center mb-3 pb-2 border-bottom">
      <h1 class="h3 mb-0">Категории ароматов</h1>
    </div>

    <div class="row g-4 align-items-start">
      <aside class="col-lg-3">
        <div v-if="stats" class="card card-body mb-3">
          <h6 class="text-uppercase text-muted small mb-2">Сводка</h6>
          <div class="d-flex justify-content-between small py-1 border-bottom"><span>Всего категорий</span><strong>{{ stats.total }}</strong></div>
          <div class="d-flex justify-content-between small py-1"><span>С изображением</span><strong>{{ stats.with_picture }}</strong></div>
        </div>
        <div class="card card-body mb-3">
          <h6 class="text-uppercase text-muted small mb-2">Фильтры</h6>
          <div class="mb-2">
            <label class="form-label small text-muted mb-1">Название</label>
            <input v-model="filters.name" type="text" class="form-control form-control-sm" placeholder="Например: Цветочные">
          </div>
          <div class="mb-3">
            <label class="form-label small text-muted mb-1">Описание</label>
            <input v-model="filters.description" type="text" class="form-control form-control-sm" placeholder="Ключевое слово...">
          </div>
          <button class="btn btn-outline-secondary btn-sm w-100" @click="resetFilters">Сбросить фильтры</button>
        </div>
      </aside>

      <section class="col-lg-9">
        <form @submit.prevent.stop="onCategoryAdd" class="card card-body mb-3">
          <h6 class="text-uppercase text-muted small mb-2">Новая категория</h6>
          <div class="row g-2 align-items-center">
            <div class="col-md-3"><div class="form-floating"><input v-model="catToAdd.name" type="text" class="form-control" id="cName" placeholder="Название" required><label for="cName">Название</label></div></div>
            <div class="col-md-4"><div class="form-floating"><input v-model="catToAdd.description" type="text" class="form-control" id="cDesc" placeholder="Описание"><label for="cDesc">Описание</label></div></div>
            <div class="col-md-5"><input ref="addPicRef" type="file" accept="image/*" class="form-control" @change="onAddPicChange"></div>
            <div v-if="addPicPreview" class="col-auto mt-2"><img :src="addPicPreview" class="rounded border" style="max-height: 60px; cursor: pointer" @click="activeImageUrl = addPicPreview" data-bs-toggle="modal" data-bs-target="#catZoomModal"></div>
            <div class="col-12 mt-2 d-flex justify-content-end"><button class="btn btn-primary btn-sm px-4">Сохранить категорию</button></div>
          </div>
        </form>

        <div class="table-responsive">
          <table class="table table-hover table-bordered align-middle mb-0">
            <thead class="table-light align-middle text-nowrap">
              <tr>
                <th class="text-center" style="width: 1%">Фото</th>
                <th style="width: 180px">Название</th>
                <th>Описание</th>
                <th class="text-end" style="width: 1%">Действия</th>
              </tr>
            </thead>
            <tbody :class="{ 'opacity-50': loading }">
              <tr v-if="loading && !categories.length"><td colspan="4" class="text-muted py-3">Загрузка...</td></tr>
              <tr v-else-if="!categories.length"><td colspan="4" class="text-center text-muted py-4">Категории не найдены.</td></tr>
              <tr v-for="item in categories" :key="item.id">
                <td class="text-center">
                  <img v-if="item.picture" :src="item.picture" loading="lazy" class="rounded border" style="width: 56px; height: 42px; object-fit: cover; cursor: pointer" @click="activeImageUrl = item.picture" data-bs-toggle="modal" data-bs-target="#catZoomModal">
                  <span v-else class="text-muted small">—</span>
                </td>
                <td class="fw-semibold">{{ item.name }}</td>
                <td class="text-muted small">{{ item.description || '—' }}</td>
                <td class="text-end text-nowrap">
                  <div class="d-inline-flex gap-1">
                    <button class="btn btn-success btn-sm" @click="onEditClick(item)" data-bs-toggle="modal" data-bs-target="#editCatModal"><i class="bi bi-pen-fill"></i></button>
                    <button class="btn btn-danger btn-sm" @click="onRemoveClick(item)"><i class="bi bi-x"></i></button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <Pagination :page="page" :total="total" @change="fetchCategories" />
      </section>
    </div>

    <div class="modal fade" id="editCatModal" tabindex="-1">
      <div class="modal-dialog"><div class="modal-content">
        <div class="modal-header"><h5 class="modal-title">Редактировать категорию</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>
        <div class="modal-body">
          <div class="form-floating mb-3"><input v-model="catToEdit.name" type="text" class="form-control" id="ecName" placeholder="Название"><label for="ecName">Название</label></div>
          <div class="form-floating mb-3"><textarea v-model="catToEdit.description" class="form-control" id="ecDesc" style="height: 80px" placeholder="Описание"></textarea><label for="ecDesc">Описание</label></div>
          <div class="mb-3"><label class="form-label small text-muted">Изменить изображение</label><input ref="editPicRef" type="file" accept="image/*" class="form-control" @change="onEditPicChange"></div>
          <img v-if="editPicPreview || catToEdit.picture" :src="editPicPreview || catToEdit.picture" class="rounded border" style="max-height: 90px">
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Закрыть</button>
          <button type="button" class="btn btn-primary" data-bs-dismiss="modal" @click="onUpdateCategory">Сохранить</button>
        </div>
      </div></div>
    </div>

    <div class="modal fade" id="catZoomModal" tabindex="-1">
      <div class="modal-dialog modal-dialog-centered modal-lg"><div class="modal-content">
        <div class="modal-header"><h5 class="modal-title">Просмотр изображения</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>
        <div class="modal-body text-center"><img v-if="activeImageUrl" :src="activeImageUrl" class="img-fluid rounded" style="max-height: 75vh"></div>
      </div></div>
    </div>
  </div>
</template>
