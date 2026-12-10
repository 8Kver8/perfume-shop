import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import axios from 'axios'
import Cookies from 'js-cookie'
import useCartStore from './cartStore'

const useProfileStore = defineStore('profileStore', () => {
  const isAuthenticated = ref(false)
  const userName = ref(null)
  const isSuperuser = ref(false)
  const role = ref(null)
  const totpActive = ref(false)
  const loaded = ref(false)

  const homePage = computed(() => {
    if (isSuperuser.value || role.value === 'manager') return '/orders'
    return '/perfumes'
  })

  async function fetchMe() {
    const r = await axios.get('/api/profile/me/')
    axios.defaults.headers.common['X-CSRFToken'] = Cookies.get('csrftoken')

    isAuthenticated.value = r.data.is_authenticated
    const username = r.data.is_authenticated ? r.data.username : null
    if (userName.value !== username) {
      useCartStore().clear()
    }
    userName.value = username
    isSuperuser.value = r.data.is_authenticated ? r.data.is_superuser : false
    totpActive.value = r.data.is_authenticated ? Boolean(r.data.totp_active) : false

    if (!isAuthenticated.value) role.value = null
    else if (isSuperuser.value) role.value = 'admin'
    else role.value = r.data.role === 2 ? 'manager' : 'client'
    loaded.value = true
  }

  async function login(username, password) {
    if (!Cookies.get('csrftoken')) {
      await fetchMe()
    }
    axios.defaults.headers.common['X-CSRFToken'] = Cookies.get('csrftoken')
    await axios.post('/api/profile/login/', { username, password })
    await fetchMe()
  }

  async function logout() {
    axios.defaults.headers.common['X-CSRFToken'] = Cookies.get('csrftoken')
    await axios.post('/api/profile/logout/')
    await fetchMe()
  }

  return {
    isAuthenticated,
    userName,
    isSuperuser,
    role,
    totpActive,
    loaded,
    homePage,
    fetchMe,
    login,
    logout,
  }
})

export default useProfileStore
