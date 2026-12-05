from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from debug_toolbar.toolbar import debug_toolbar_urls
from rest_framework.routers import DefaultRouter

from shop.api import (
    BrandViewSet,
    CategoryViewSet,
    OrderItemViewSet,
    OrderViewSet,
    PerfumeGalleryViewSet,
    PerfumeViewSet,
    ProfileViewSet,
    UserViewSet,
)

router = DefaultRouter()
router.register('profile', ProfileViewSet, basename='profile')
router.register('users', UserViewSet, basename='users')
router.register('brands', BrandViewSet, basename='brands')
router.register('categories', CategoryViewSet, basename='categories')
router.register('perfumes', PerfumeViewSet, basename='perfumes')
router.register('gallery', PerfumeGalleryViewSet, basename='gallery')
router.register('orders', OrderViewSet, basename='orders')
router.register('order-items', OrderItemViewSet, basename='order-items')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)   + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)   + debug_toolbar_urls()
