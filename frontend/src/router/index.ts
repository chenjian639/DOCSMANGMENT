import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/pages/login.vue'),
    meta: { guest: true },
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/pages/register.vue'),
    meta: { guest: true },
  },
  {
    path: '/',
    component: () => import('@/layouts/DefaultLayout.vue'),
    meta: { auth: true },
    children: [
      { path: '', name: 'DocumentList', component: () => import('@/pages/documents/DocumentList.vue') },
      { path: 'documents/new', name: 'DocumentCreate', component: () => import('@/pages/documents/DocumentForm.vue') },
      { path: 'documents/:id', name: 'DocumentDetail', component: () => import('@/pages/documents/DocumentDetail.vue') },
      { path: 'documents/:id/edit', name: 'DocumentEdit', component: () => import('@/pages/documents/DocumentForm.vue') },
      { path: 'collections', name: 'Collections', component: () => import('@/pages/collections/CollectionList.vue') },
      { path: 'collections/:id', name: 'CollectionDetail', component: () => import('@/pages/collections/CollectionDetail.vue') },
      { path: 'categories', name: 'Categories', component: () => import('@/pages/categories/CategoryList.vue') },
      { path: 'categories/:id', name: 'CategoryDetail', component: () => import('@/pages/categories/CategoryDetail.vue') },
      { path: 'bulk-import', name: 'BulkImport', component: () => import('@/pages/BulkImport.vue') },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, _from, next) => {
  const auth = useAuthStore()
  if (to.meta.auth && !auth.token) {
    next('/login')
  } else if (to.meta.guest && auth.token) {
    next('/')
  } else {
    next()
  }
})

export default router
