<script setup>
import axios from 'axios'
import { onBeforeMount, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import Pagination from '@/components/Pagination.vue'
import useProfileStore from '@/stores/profileStore'

const { isSuperuser } = storeToRefs(useProfileStore())

const items = ref([])
const perfumes = ref([])
const page = ref(1)
const total = ref(0)
const stats = ref(null)
const loading = ref(false)
const filters = ref({ perfume_name: '', caption: '' })
const toAdd = ref({ perfume: '', caption: '' })
const toEdit = ref({})
const imgRef = ref()
const editImgRef = ref()
const editImgPreview = ref(null)
const activeImageUrl = ref(null)

function getFilterParams() {
  const params = {}
  if (filters.value.perfume_name) params.perfume_name = filters.value.perfume_name
  if (filters.value.caption) params.caption = filters.value.caption
  return params
}
function resetFilters() { filters.value = { perfume_name: '', caption: '' } }
function onEditImgChange() { const f = editImgRef.value?.files?.[0]; editImgPreview.value = f ? URL.createObjectURL(f) : null }

function showError(err, fallback) {
  const d = err.response?.data
  window.alert(d?.perfume?.[0] || d?.image?.[0] || d?.detail || fallback)
}

async function fetchGallery(newPage = page.value) {
  page.value = newPage
  loading.value = true
  try {
    const r = await axios.get('/api/gallery/', { params: { ...getFilterParams(), page: newPage } })
    items.value = r.data.results
    total.value = r.data.count
  } catch (err) {
    showError(err, 'Не удалось загрузить галерею.')
  } finally {
    loading.value = false
  }
}

async function fetchStats() {
  try {
    stats.value = (await axios.get('/api/gallery/stats/', { params: getFilterParams() })).data
  } catch {
    stats.value = null
  }
}

let perfumeSearchTimer
async function fetchPerfumes(q = '') {
  try {
    perfumes.value = (await axios.get('/api/perfumes/options/', { params: q ? { q } : {} })).data
  } catch {
    // ignore
  }
}
function searchPerfumes(q) {
  clearTimeout(perfumeSearchTimer)
  perfumeSearchTimer = setTimeout(() => fetchPerfumes(q), 200)
}

async function onAddPhoto() {
  if (!imgRef.value?.files?.[0]) return
  const fd = new FormData()
  fd.set('perfume', toAdd.value.perfume)
  fd.set('caption', toAdd.value.caption)
  fd.append('image', imgRef.value.files[0])
  try {
    await axios.post('/api/gallery/', fd)
  } catch (err) {
    showError(err, 'Не удалось загрузить фотографию.')
    return
  }
  toAdd.value = { perfume: '', caption: '' }
  imgRef.value.value = ''
  await fetchGallery(1)
  await fetchStats()
}

function onEditClick(item) {
  toEdit.value = { ...item }
  if (editImgRef.value) editImgRef.value.value = ''
  editImgPreview.value = null
}

async function onUpdatePhoto() {
  const fd = new FormData()
  fd.set('perfume', toEdit.value.perfume)
  fd.set('caption', toEdit.value.caption || '')
  if (editImgRef.value?.files?.[0]) fd.append('image', editImgRef.value.files[0])
  try {
    await axios.patch(`/api/gallery/${toEdit.value.id}/`, fd)
  } catch (err) {
    showError(err, 'Ошибка сохранения.')
    return
  }
  await fetchGallery(page.value)
  await fetchStats()
}

async function onRemoveClick(item) {
  if (!window.confirm('Удалить эту фотографию?')) return
  try {
    await axios.delete(`/api/gallery/${item.id}/`)
  } catch (err) {
    showError(err, 'Не удалось удалить фотографию.')
    return
  }
  if (items.value.length === 1 && page.value > 1) page.value--
  await fetchGallery(page.value)
  await fetchStats()
}

let filterTimer
watch(filters, () => { clearTimeout(filterTimer); filterTimer = setTimeout(() => { fetchGallery(1); fetchStats() }, 200) }, { deep: true })
onBeforeMount(() => { fetchPerfumes(); fetchGallery(); fetchStats() })
</script>

<template>
  <div class="container my-4">
    <div class="d-flex justify-content-between align-items-center mb-3 pb-2 border-bottom">
      <h1 class="h3 mb-0">Галерея парфюмерии</h1>
    </div>

    <datalist id="galPerfumesList">
      <option v-for="p in perfumes" :key="p.id" :value="p.id">{{ p.name }}</option>
    </datalist>

    <div class="row g-4 align-items-start">
      <aside class="col-lg-3">
        <div v-if="stats" class="card card-body mb-3">
          <h6 class="text-uppercase text-muted small mb-2">Сводка</h6>
          <div class="d-flex justify-content-between small py-1 border-bottom"><span>Всего фото</span><strong>{{ stats.total }}</strong></div>
          <div class="d-flex justify-content-between small py-1"><span>Парфюмов с фото</span><strong>{{ stats.perfumes_with_gallery }}</strong></div>
        </div>
        <div class="card card-body mb-3">
          <h6 class="text-uppercase text-muted small mb-2">Фильтры</h6>
          <div class="mb-2"><label class="form-label small text-muted mb-1">Название парфюма</label><input v-model="filters.perfume_name" type="text" class="form-control form-control-sm" placeholder="Например: Rose"></div>
          <div class="mb-3"><label class="form-label small text-muted mb-1">Подпись</label><input v-model="filters.caption" type="text" class="form-control form-control-sm" placeholder="Поиск по подписи..."></div>
          <button class="btn btn-outline-secondary btn-sm w-100" @click="resetFilters">Сбросить фильтры</button>
        </div>
      </aside>

      <section class="col-lg-9">
        <form @submit.prevent.stop="onAddPhoto" class="card card-body mb-3">
          <h6 class="text-uppercase text-muted small mb-2">Новая фотография</h6>
          <div class="row g-2 mb-2">
            <div class="col-md-6">
              <div class="form-floating">
                <input v-model="toAdd.perfume" @input="searchPerfumes(toAdd.perfume)" type="text" list="galPerfumesList" class="form-control" id="gPerfume" placeholder="ID или название" autocomplete="off" required>
                <label for="gPerfume">Парфюм (выберите ID из списка)</label>
              </div>
            </div>
            <div class="col-md-6">
              <div class="form-floating">
                <input v-model="toAdd.caption" type="text" class="form-control" id="gCaption" placeholder="Подпись">
                <label for="gCaption">Подпись</label>
              </div>
            </div>
          </div>
          <div class="row g-2 align-items-center">
            <div class="col-md-9"><input ref="imgRef" type="file" accept="image/*" class="form-control" required></div>
            <div class="col-md-3 d-flex justify-content-end"><button class="btn btn-primary w-100">Загрузить</button></div>
          </div>
        </form>

        <p v-if="loading && !items.length" class="text-muted">Загрузка...</p>
        <p v-else-if="!items.length" class="text-muted">Фотографии не найдены.</p>
        <div v-else class="row row-cols-2 row-cols-md-4 g-3" :class="{ 'opacity-50': loading }">
          <div v-for="item in items" :key="item.id" class="col">
            <div class="card h-100">
              <img :src="item.image" loading="lazy" class="card-img-top" style="height: 140px; object-fit: cover; cursor: pointer" @click="activeImageUrl = item.image" data-bs-toggle="modal" data-bs-target="#galZoomModal">
              <div class="card-body p-2 d-flex flex-column">
                <div class="small fw-semibold">{{ item.perfume_name || ('Парфюм #' + item.perfume) }}</div>
                <div v-if="item.brand_name" class="small text-muted">{{ item.brand_name }}</div>
                <div class="small text-muted mb-2">{{ item.caption || 'Без подписи' }}</div>
                <div class="d-flex gap-1 mt-auto">
                  <button class="btn btn-success btn-sm flex-grow-1" @click="onEditClick(item)" data-bs-toggle="modal" data-bs-target="#editGalleryModal"><i class="bi bi-pen-fill"></i></button>
                  <button v-if="isSuperuser" class="btn btn-danger btn-sm flex-grow-1" @click="onRemoveClick(item)"><i class="bi bi-x"></i></button>
                </div>
              </div>
            </div>
          </div>
        </div>
        <Pagination :page="page" :total="total" @change="fetchGallery" />
      </section>
    </div>

    <div class="modal fade" id="editGalleryModal" tabindex="-1">
      <div class="modal-dialog"><div class="modal-content">
        <div class="modal-header"><h5 class="modal-title">Редактировать фото</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>
        <div class="modal-body">
          <div class="mb-3">
            <label class="form-label small text-muted">Парфюм (ID)</label>
            <input v-model="toEdit.perfume" @input="searchPerfumes(toEdit.perfume)" type="text" list="galPerfumesList" class="form-control" autocomplete="off">
          </div>
          <div class="mb-3"><label class="form-label small text-muted">Подпись</label><input v-model="toEdit.caption" type="text" class="form-control"></div>
          <div class="mb-3"><label class="form-label small text-muted">Заменить изображение</label><input ref="editImgRef" type="file" accept="image/*" class="form-control" @change="onEditImgChange"></div>
          <img v-if="editImgPreview || toEdit.image" :src="editImgPreview || toEdit.image" class="rounded border" style="max-height: 110px">
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Закрыть</button>
          <button type="button" class="btn btn-primary" data-bs-dismiss="modal" @click="onUpdatePhoto">Сохранить</button>
        </div>
      </div></div>
    </div>

    <div class="modal fade" id="galZoomModal" tabindex="-1">
      <div class="modal-dialog modal-dialog-centered modal-lg"><div class="modal-content">
        <div class="modal-header"><h5 class="modal-title">Просмотр изображения</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>
        <div class="modal-body text-center"><img v-if="activeImageUrl" :src="activeImageUrl" class="img-fluid rounded" style="max-height: 75vh"></div>
      </div></div>
    </div>
  </div>
</template>
