<script setup>
import { computed } from 'vue'

const props = defineProps({
  page: Number,
  total: Number,
  pageSize: { type: Number, default: 12 },
})
const emit = defineEmits(['change'])

const pagesCount = computed(() => Math.ceil(props.total / props.pageSize))

function go(p) {
  if (p >= 1 && p <= pagesCount.value) {
    emit('change', p)
  }
}
</script>

<template>
  <nav v-if="pagesCount > 1" aria-label="Навигация по страницам" class="mt-3">
    <ul class="pagination justify-content-center mb-0">
      <li class="page-item" :class="{ disabled: page <= 1 }">
        <a class="page-link" href="#" @click.prevent="go(page - 1)">Предыдущая</a>
      </li>

      <li v-if="page - 1 > 0" class="page-item">
        <a class="page-link" href="#" @click.prevent="go(page - 1)">{{ page - 1 }}</a>
      </li>
      <li class="page-item active">
        <span class="page-link">{{ page }}</span>
      </li>
      <li v-if="page + 1 <= pagesCount" class="page-item">
        <a class="page-link" href="#" @click.prevent="go(page + 1)">{{ page + 1 }}</a>
      </li>
      <li v-if="page + 2 <= pagesCount" class="page-item">
        <a class="page-link" href="#" @click.prevent="go(page + 2)">{{ page + 2 }}</a>
      </li>
      <li v-if="page + 3 <= pagesCount" class="page-item">
        <a class="page-link" href="#" @click.prevent="go(page + 3)">{{ page + 3 }}</a>
      </li>

      <li class="page-item" :class="{ disabled: page >= pagesCount }">
        <a class="page-link" href="#" @click.prevent="go(page + 1)">Следующая</a>
      </li>
    </ul>
  </nav>
</template>
