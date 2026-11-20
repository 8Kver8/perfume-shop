import { createRouter, createWebHistory } from 'vue-router'
import MainPage from '@/pages/MainPage.vue'
import LoginPage from '@/pages/LoginPage.vue'
import BrandsPage from '@/pages/BrandsPage.vue'
import CategoriesPage from '@/pages/CategoriesPage.vue'
import PerfumesPage from '@/pages/PerfumesPage.vue'
import GalleryPage from '@/pages/GalleryPage.vue'
import OrdersPage from '@/pages/OrdersPage.vue'
import OrderItemsPage from '@/pages/OrderItemsPage.vue'
import CartPage from '@/pages/CartPage.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  linkActiveClass: 'active',
  routes: [
    { path: '/', component: MainPage },
    { path: '/login', component: LoginPage },
    { path: '/brands', component: BrandsPage },
    { path: '/categories', component: CategoriesPage },
    { path: '/perfumes', component: PerfumesPage },
    { path: '/gallery', component: GalleryPage },
    { path: '/orders', component: OrdersPage },
    { path: '/order-items', component: OrderItemsPage },
    { path: '/cart', component: CartPage },
  ],
})

export default router
