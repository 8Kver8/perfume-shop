import { createRouter, createWebHistory } from 'vue-router'
import MainPage from '@/pages/MainPage.vue'
import LoginPage from '@/pages/LoginPage.vue'
import TotpPage from '@/pages/TotpPage.vue'
import BrandsPage from '@/pages/BrandsPage.vue'
import CategoriesPage from '@/pages/CategoriesPage.vue'
import PerfumesPage from '@/pages/PerfumesPage.vue'
import GalleryPage from '@/pages/GalleryPage.vue'
import OrdersPage from '@/pages/OrdersPage.vue'
import OrderItemsPage from '@/pages/OrderItemsPage.vue'
import CartPage from '@/pages/CartPage.vue'
import useProfileStore from '@/stores/profileStore'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  linkActiveClass: 'active',
  routes: [
    { path: '/', component: MainPage },
    { path: '/login', component: LoginPage },
    { path: '/totp', component: TotpPage, meta: { roles: ['admin', 'manager'] } },
    { path: '/brands', component: BrandsPage, meta: { roles: ['admin'] } },
    { path: '/categories', component: CategoriesPage, meta: { roles: ['admin'] } },
    { path: '/perfumes', component: PerfumesPage, meta: { roles: ['admin', 'manager', 'client'] } },
    { path: '/gallery', component: GalleryPage, meta: { roles: ['admin', 'manager'] } },
    { path: '/orders', component: OrdersPage, meta: { roles: ['admin', 'client', 'manager'] } },
    { path: '/order-items', component: OrderItemsPage, meta: { roles: ['admin'] } },
    { path: '/cart', component: CartPage, meta: { roles: ['client'] } },
  ],
})

router.beforeEach(async (to) => {
  const profile = useProfileStore()
  const allowedRoles = to.meta.roles
  if (!profile.loaded) {
    try {
      await profile.fetchMe()
    } catch {
      if (allowedRoles) return '/login'
    }
  }
  if (!allowedRoles) return
  if (!profile.isAuthenticated) return '/login'
  if (!allowedRoles.includes(profile.role)) return profile.homePage
})

export default router
