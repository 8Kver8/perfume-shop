<script setup>
import axios from 'axios'
import { computed, onBeforeMount, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import Pagination from '@/components/Pagination.vue'
import useProfileStore from '@/stores/profileStore'
import useCartStore from '@/stores/cartStore'

const { isSuperuser, role } = storeToRefs(useProfileStore())
const canManage = computed(() => isSuperuser.value || role.value === 'manager')
const cart = useCartStore()

const cartItems = computed(() => {
  const map = {}
  for (const item of cart.items) map[item.id] = item
  return map
})

const perfumes = ref([])
const brands = ref([])
const categories = ref([])
const page = ref(1)
const total = ref(0)
const stats = ref(null)
const loading = ref(false)

const filters = ref({ name: '', description: '', brand: '', category: '', volume_ml: '', price_min: '', price_max: '', stock_min: '', stock_max: '' })
const perfumeToAdd = ref({ name: '', brand: null, category: null, description: '', volume_ml: 50, price: '7500.00', stock_quantity: 10 })
const perfumeToEdit = ref({})

const addBottleRef = ref()
const addGalleryRef = ref()
const editBottleRef = ref()
const editGalleryRef = ref()
const addPreviews = ref([])
const editPreviews = ref([])

const albumTitle = ref('')
const albumUrls = ref([])
const albumIndex = ref(0)

function getFilterParams() {
  const params = {}
  for (const [k, v] of Object.entries(filters.value)) {
    if (v !== '' && v !== null) params[k] = v
  }
  return params
}

function resetFilters() {
  filters.value = { name: '', description: '', brand: '', category: '', volume_ml: '', price_min: '', price_max: '', stock_min: '', stock_max: '' }
}

function showError(err, fallback) {
  const d = err.response?.data
  window.alert(d?.bottle_image?.[0] || d?.image?.[0] || d?.name?.[0] || d?.detail || fallback)
}

function getAllImages(perfume) {
  const urls = []
  if (perfume.bottle_image) urls.push(perfume.bottle_image)
  for (const photo of perfume.gallery || []) {
    if (photo.image) urls.push(photo.image)
  }
  return urls
}

function openAlbum(perfume, startIndex = 0) {
  albumTitle.value = perfume.name || 'Альбом фотографий'
  albumUrls.value = getAllImages(perfume)
  albumIndex.value = startIndex
}

function stepAlbum(delta) {
  const len = albumUrls.value.length
  if (len > 1) albumIndex.value = (albumIndex.value + delta + len) % len
}

function onAddGalleryChange(e) { addPreviews.value = Array.from(e.target.files || []).map(f => URL.createObjectURL(f)) }
function onEditGalleryChange(e) { editPreviews.value = Array.from(e.target.files || []).map(f => URL.createObjectURL(f)) }

async function uploadGallery(perfumeId, files) {
  if (!files) return
  for (const file of files) {
    const fd = new FormData()
    fd.append('perfume', perfumeId)
    fd.append('image', file)
    await axios.post('/api/gallery/', fd)
  }
}

async function fetchPerfumes(newPage = page.value) {
  page.value = newPage
  loading.value = true
  try {
    const r = await axios.get('/api/perfumes/', { params: { ...getFilterParams(), page: newPage } })
    perfumes.value = r.data.results
    total.value = r.data.count
  } catch (err) {
    showError(err, 'Не удалось загрузить парфюмы.')
  } finally {
    loading.value = false
  }
}

async function fetchStats() {
  if (!canManage.value) return
  try {
    stats.value = (await axios.get('/api/perfumes/stats/', { params: getFilterParams() })).data
  } catch {
    stats.value = null
  }
}

async function fetchOptions() {
  try {
    const [bRes, cRes] = await Promise.all([
      axios.get('/api/brands/options/'),
      axios.get('/api/categories/options/'),
    ])
    brands.value = bRes.data
    categories.value = cRes.data
  } catch {
    // ignore
  }
}

async function onPerfumeAdd() {
  const fd = new FormData()
  fd.set('name', perfumeToAdd.value.name)
  fd.set('brand', perfumeToAdd.value.brand)
  if (perfumeToAdd.value.category) fd.set('category', perfumeToAdd.value.category)
  fd.set('description', perfumeToAdd.value.description || '')
  fd.set('volume_ml', perfumeToAdd.value.volume_ml)
  fd.set('price', perfumeToAdd.value.price)
  fd.set('stock_quantity', perfumeToAdd.value.stock_quantity)
  if (addBottleRef.value?.files?.[0]) fd.append('bottle_image', addBottleRef.value.files[0])
  try {
    const r = await axios.post('/api/perfumes/', fd)
    await uploadGallery(r.data.id, addGalleryRef.value?.files)
  } catch (err) {
    showError(err, 'Не удалось добавить парфюм.')
    return
  }
  perfumeToAdd.value = { name: '', brand: null, category: null, description: '', volume_ml: 50, price: '7500.00', stock_quantity: 10 }
  if (addBottleRef.value) addBottleRef.value.value = ''
  if (addGalleryRef.value) addGalleryRef.value.value = ''
  addPreviews.value = []
  await fetchPerfumes(1)
  await fetchStats()
}

function onEditClick(item) {
  perfumeToEdit.value = { ...item }
  if (editBottleRef.value) editBottleRef.value.value = ''
  if (editGalleryRef.value) editGalleryRef.value.value = ''
  editPreviews.value = []
}

async function onUpdatePerfume() {
  const fd = new FormData()
  fd.set('name', perfumeToEdit.value.name)
  fd.set('brand', perfumeToEdit.value.brand)
  fd.set('category', perfumeToEdit.value.category ?? '')
  fd.set('description', perfumeToEdit.value.description || '')
  fd.set('volume_ml', perfumeToEdit.value.volume_ml)
  fd.set('price', perfumeToEdit.value.price)
  fd.set('stock_quantity', perfumeToEdit.value.stock_quantity)
  if (editBottleRef.value?.files?.[0]) fd.append('bottle_image', editBottleRef.value.files[0])
  try {
    await axios.patch(`/api/perfumes/${perfumeToEdit.value.id}/`, fd)
    await uploadGallery(perfumeToEdit.value.id, editGalleryRef.value?.files)
  } catch (err) {
    showError(err, 'Ошибка сохранения.')
    return
  }
  editPreviews.value = []
  await fetchPerfumes(page.value)
  await fetchStats()
}

async function onRemoveClick(item) {
  if (!window.confirm(`Удалить парфюм «${item.name}»?`)) return
  try {
    await axios.delete(`/api/perfumes/${item.id}/`)
  } catch (err) {
    showError(err, 'Не удалось удалить парфюм.')
    return
  }
  if (perfumes.value.length === 1 && page.value > 1) page.value--
  await fetchPerfumes(page.value)
  await fetchStats()
}

let filterTimer
watch(filters, () => { clearTimeout(filterTimer); filterTimer = setTimeout(() => { fetchPerfumes(1); fetchStats() }, 200) }, { deep: true })
onBeforeMount(() => { fetchOptions(); fetchPerfumes(); fetchStats() })
</script>

<template>
  <div class="container my-4">
    <div class="d-flex justify-content-between align-items-center mb-3 pb-2 border-bottom">
      <h1 class="h3 mb-0">{{ canManage ? 'Парфюмы' : 'Каталог ароматов' }}</h1>
      <a v-if="isSuperuser" href="/api/perfumes/generate-excel/" class="btn btn-success btn-sm">
        <i class="bi bi-file-earmark-excel me-1"></i>Excel
      </a>
    </div>

    <div class="row g-4 align-items-start">
      <aside class="col-lg-3">
        <div v-if="canManage && stats" class="card card-body mb-3">
          <h6 class="text-uppercase text-muted small mb-2">Статистика</h6>
          <div class="d-flex justify-content-between small py-1 border-bottom"><span>Ароматов</span><strong>{{ stats.total }}</strong></div>
          <div class="d-flex justify-content-between small py-1 border-bottom"><span>Нет в наличии</span><strong>{{ stats.out_of_stock }}</strong></div>
          <div class="d-flex justify-content-between small py-1 border-bottom"><span>Средняя цена</span><strong>{{ stats.average_price ? Math.round(stats.average_price) + ' ₽' : '—' }}</strong></div>
          <div v-if="stats.min_price != null" class="d-flex justify-content-between small py-1"><span>Мин. / Макс.</span><strong>{{ Number(stats.min_price).toFixed(0) }}–{{ Number(stats.max_price).toFixed(0) }}</strong></div>
        </div>

        <div class="card card-body mb-3">
          <h6 class="text-uppercase text-muted small mb-2">Фильтры</h6>
          <div class="mb-2">
            <label class="form-label small text-muted mb-1">Название</label>
            <input v-model="filters.name" type="text" class="form-control form-control-sm" placeholder="Например: Rose">
          </div>
          <div class="mb-2">
            <label class="form-label small text-muted mb-1">Описание</label>
            <input v-model="filters.description" type="text" class="form-control form-control-sm" placeholder="Например: сандал, ирис...">
          </div>
          <div class="mb-2">
            <label class="form-label small text-muted mb-1">Бренд</label>
            <select v-model="filters.brand" class="form-select form-select-sm">
              <option value="">Все бренды</option>
              <option v-for="b in brands" :key="b.id" :value="b.id">{{ b.name }}</option>
            </select>
          </div>
          <div class="mb-2">
            <label class="form-label small text-muted mb-1">Категория</label>
            <select v-model="filters.category" class="form-select form-select-sm">
              <option value="">Все категории</option>
              <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option>
            </select>
          </div>
          <div class="mb-2">
            <label class="form-label small text-muted mb-1">Объём, мл</label>
            <input v-model="filters.volume_ml" type="number" min="0" class="form-control form-control-sm" placeholder="30 / 50 / 75 / 100">
          </div>
          <div class="row g-2 mb-2">
            <div class="col-6"><label class="form-label small text-muted mb-1">Цена от</label><input v-model="filters.price_min" type="number" min="0" class="form-control form-control-sm"></div>
            <div class="col-6"><label class="form-label small text-muted mb-1">Цена до</label><input v-model="filters.price_max" type="number" min="0" class="form-control form-control-sm"></div>
          </div>
          <div v-if="canManage" class="row g-2 mb-3">
            <div class="col-6"><label class="form-label small text-muted mb-1">Остаток от</label><input v-model="filters.stock_min" type="number" min="0" class="form-control form-control-sm"></div>
            <div class="col-6"><label class="form-label small text-muted mb-1">Остаток до</label><input v-model="filters.stock_max" type="number" min="0" class="form-control form-control-sm"></div>
          </div>
          <button class="btn btn-outline-secondary btn-sm w-100 mt-1" @click="resetFilters">Сбросить фильтры</button>
        </div>
      </aside>

      <section class="col-lg-9">
        <form v-if="canManage" @submit.prevent.stop="onPerfumeAdd" class="card card-body mb-3">
          <h6 class="text-uppercase text-muted small mb-2">Новый парфюм</h6>
          <div class="row g-2 mb-2">
            <div class="col-md-4"><div class="form-floating"><input v-model="perfumeToAdd.name" type="text" class="form-control" id="pName" placeholder="Название" required><label for="pName">Название</label></div></div>
            <div class="col-md-4">
              <div class="form-floating">
                <select v-model="perfumeToAdd.brand" class="form-select" id="pBrand" required>
                  <option :value="null" disabled>Выберите бренд</option>
                  <option v-for="b in brands" :key="b.id" :value="b.id">{{ b.name }}</option>
                </select>
                <label for="pBrand">Бренд</label>
              </div>
            </div>
            <div class="col-md-4">
              <div class="form-floating">
                <select v-model="perfumeToAdd.category" class="form-select" id="pCat">
                  <option :value="null">Без категории</option>
                  <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option>
                </select>
                <label for="pCat">Категория</label>
              </div>
            </div>
          </div>
          <div class="row g-2 mb-2">
            <div class="col-md-2"><div class="form-floating"><input v-model="perfumeToAdd.volume_ml" type="number" class="form-control" id="pVol" required><label for="pVol">Мл</label></div></div>
            <div class="col-md-3"><div class="form-floating"><input v-model="perfumeToAdd.price" type="number" step="0.01" class="form-control" id="pPrice" required><label for="pPrice">Цена, ₽</label></div></div>
            <div class="col-md-2"><div class="form-floating"><input v-model="perfumeToAdd.stock_quantity" type="number" class="form-control" id="pStock" required><label for="pStock">Остаток</label></div></div>
            <div class="col-md-5"><div class="form-floating"><input v-model="perfumeToAdd.description" type="text" class="form-control" id="pDesc" placeholder="Описание"><label for="pDesc">Описание и ноты</label></div></div>
          </div>
          <div class="row g-2 align-items-end">
            <div class="col-md-5"><label class="form-label small text-muted mb-1">Главное фото флакона</label><input ref="addBottleRef" type="file" accept="image/*" class="form-control form-control-sm"></div>
            <div class="col-md-5"><label class="form-label small text-muted mb-1">Фотографии в альбом</label><input ref="addGalleryRef" type="file" accept="image/*" multiple class="form-control form-control-sm" @change="onAddGalleryChange"></div>
            <div class="col-md-2"><button class="btn btn-primary btn-sm w-100 py-2">Сохранить</button></div>
            <div v-if="addPreviews.length" class="col-12 d-flex flex-wrap gap-2 mt-2"><img v-for="u in addPreviews" :key="u" :src="u" class="rounded border" style="width: 56px; height: 56px; object-fit: cover"></div>
          </div>
        </form>

        <div class="table-responsive">
          <table class="table table-hover table-bordered align-middle mb-0">
            <thead class="table-light align-middle text-nowrap">
              <tr>
                <th class="text-center" style="width: 1%">Фото</th>
                <th>Аромат</th>
                <th>Бренд / Категория</th>
                <th style="width: 1%">Объём</th>
                <th style="width: 1%">Цена</th>
                <th style="width: 1%">Остаток</th>
                <th class="text-end" style="width: 1%">Действия</th>
              </tr>
            </thead>
            <tbody :class="{ 'opacity-50': loading }">
              <tr v-if="loading && !perfumes.length"><td colspan="7" class="text-muted py-3">Загрузка...</td></tr>
              <tr v-else-if="!perfumes.length"><td colspan="7" class="text-center text-muted py-4">Парфюмы не найдены.</td></tr>
              <tr v-for="item in perfumes" :key="item.id">
                <td class="text-center">
                  <a v-if="getAllImages(item).length" href="#" class="d-inline-block text-decoration-none" data-bs-toggle="modal" data-bs-target="#albumModal" @click.prevent="openAlbum(item, 0)">
                    <img :src="getAllImages(item)[0]" :alt="item.name" loading="lazy" class="rounded border d-block mx-auto" style="width: 60px; height: 46px; object-fit: cover">
                    <span v-if="getAllImages(item).length > 1" class="d-block text-muted mt-1" style="font-size: 0.72rem; line-height: 1">{{ getAllImages(item).length }} фото</span>
                  </a>
                  <span v-else class="text-muted small">—</span>
                </td>
                <td><div class="fw-semibold">{{ item.name }}</div><div v-if="item.description" class="small text-muted">{{ item.description }}</div></td>
                <td><div>{{ item.brand_name }}</div><div class="small text-muted">{{ item.category_name || 'Без категории' }}</div></td>
                <td class="text-nowrap">{{ item.volume_ml }} мл</td>
                <td class="fw-semibold text-nowrap">{{ item.price }} ₽</td>
                <td class="text-nowrap">{{ item.stock_quantity }} шт.</td>
                <td class="text-end text-nowrap">
                  <div class="d-inline-flex align-items-center gap-1">
                    <template v-if="role === 'client'">
                      <template v-if="cartItems[item.id]">
                        <button class="btn btn-outline-secondary btn-sm" type="button" @click="cart.changeQuantity(cartItems[item.id], -1)">−</button>
                        <span class="px-1 small fw-semibold">{{ cartItems[item.id].quantity }}</span>
                        <button class="btn btn-outline-secondary btn-sm" type="button" :disabled="cartItems[item.id].quantity >= item.stock_quantity" @click="cart.add(item)">+</button>
                      </template>
                      <button v-else class="btn btn-outline-primary btn-sm" type="button" :disabled="item.stock_quantity < 1" @click="cart.add(item)" title="В корзину">
                        <i class="bi bi-cart-plus"></i>
                      </button>
                    </template>
                    <button v-if="canManage" class="btn btn-success btn-sm" @click="onEditClick(item)" data-bs-toggle="modal" data-bs-target="#editPerfumeModal"><i class="bi bi-pen-fill"></i></button>
                    <button v-if="isSuperuser" class="btn btn-danger btn-sm" @click="onRemoveClick(item)"><i class="bi bi-x"></i></button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <Pagination :page="page" :total="total" @change="fetchPerfumes" />
      </section>
    </div>

    <div v-if="canManage" class="modal fade" id="editPerfumeModal" tabindex="-1">
      <div class="modal-dialog modal-lg"><div class="modal-content">
        <div class="modal-header"><h5 class="modal-title">Редактировать парфюм</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>
        <div class="modal-body">
          <div class="row g-2 mb-3">
            <div class="col-md-6"><label class="form-label small text-muted">Название</label><input v-model="perfumeToEdit.name" type="text" class="form-control"></div>
            <div class="col-md-3"><label class="form-label small text-muted">Бренд</label><select v-model="perfumeToEdit.brand" class="form-select"><option v-for="b in brands" :key="b.id" :value="b.id">{{ b.name }}</option></select></div>
            <div class="col-md-3"><label class="form-label small text-muted">Категория</label><select v-model="perfumeToEdit.category" class="form-select"><option :value="null">Без категории</option><option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option></select></div>
          </div>
          <div class="mb-3"><label class="form-label small text-muted">Описание</label><textarea v-model="perfumeToEdit.description" class="form-control" rows="2"></textarea></div>
          <div class="row g-2 mb-3">
            <div class="col-4"><label class="form-label small text-muted">Объём</label><input v-model="perfumeToEdit.volume_ml" type="number" class="form-control"></div>
            <div class="col-4"><label class="form-label small text-muted">Цена</label><input v-model="perfumeToEdit.price" type="number" step="0.01" class="form-control"></div>
            <div class="col-4"><label class="form-label small text-muted">Остаток</label><input v-model="perfumeToEdit.stock_quantity" type="number" class="form-control"></div>
          </div>
          <div class="mb-3"><label class="form-label small text-muted">Заменить главное фото</label><input ref="editBottleRef" type="file" accept="image/*" class="form-control"></div>
          <div class="mb-3"><label class="form-label small text-muted">Добавить фото в альбом</label><input ref="editGalleryRef" type="file" accept="image/*" multiple class="form-control" @change="onEditGalleryChange"></div>
          <div v-if="editPreviews.length" class="d-flex flex-wrap gap-2"><img v-for="u in editPreviews" :key="u" :src="u" class="rounded border" style="width: 68px; height: 68px; object-fit: cover"></div>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Закрыть</button>
          <button type="button" class="btn btn-primary" data-bs-dismiss="modal" @click="onUpdatePerfume">Сохранить</button>
        </div>
      </div></div>
    </div>

    <div class="modal fade" id="albumModal" tabindex="-1">
      <div class="modal-dialog modal-lg modal-dialog-centered"><div class="modal-content">
        <div class="modal-header"><h5 class="modal-title">{{ albumTitle }}</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>
        <div class="modal-body text-center">
          <div v-if="albumUrls.length" class="d-flex align-items-center justify-content-center gap-3">
            <button v-if="albumUrls.length > 1" type="button" class="btn btn-secondary" @click="stepAlbum(-1)">‹</button>
            <img :src="albumUrls[albumIndex]" class="img-fluid rounded" style="max-height: 60vh; object-fit: contain">
            <button v-if="albumUrls.length > 1" type="button" class="btn btn-secondary" @click="stepAlbum(1)">›</button>
          </div>
          <div v-if="albumUrls.length > 1" class="small text-muted mt-2">{{ albumIndex + 1 }} / {{ albumUrls.length }}</div>
          <div v-if="albumUrls.length > 1" class="d-flex justify-content-center flex-wrap gap-2 mt-3">
            <button v-for="(u, i) in albumUrls" :key="u + i" type="button" class="p-0 border rounded overflow-hidden" :class="i === albumIndex ? 'border-primary border-2' : ''" style="width: 56px; height: 56px" @click="albumIndex = i">
              <img :src="u" style="width: 100%; height: 100%; object-fit: cover">
            </button>
          </div>
        </div>
      </div></div>
    </div>
  </div>
</template>
