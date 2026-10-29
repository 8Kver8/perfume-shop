from rest_framework import mixins
from rest_framework.viewsets import GenericViewSet

from shop.models import Brand, Category, Order, OrderItem, Perfume, PerfumeGallery
from shop.serializers import (
    BrandSerializer,
    CategorySerializer,
    OrderItemSerializer,
    OrderSerializer,
    PerfumeGallerySerializer,
    PerfumeSerializer,
)


class BrandViewSet(
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    mixins.DestroyModelMixin,
    GenericViewSet,
):
    queryset = Brand.objects.all().order_by('-id')
    serializer_class = BrandSerializer


class CategoryViewSet(
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    mixins.DestroyModelMixin,
    GenericViewSet,
):
    queryset = Category.objects.all().order_by('-id')
    serializer_class = CategorySerializer


class PerfumeViewSet(
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    mixins.DestroyModelMixin,
    GenericViewSet,
):
    queryset = Perfume.objects.select_related('brand', 'category').prefetch_related('gallery').order_by('-id')
    serializer_class = PerfumeSerializer


class OrderViewSet(
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    mixins.DestroyModelMixin,
    GenericViewSet,
):
    queryset = Order.objects.all().order_by('-id')
    serializer_class = OrderSerializer


class OrderItemViewSet(
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    mixins.DestroyModelMixin,
    GenericViewSet,
):
    queryset = OrderItem.objects.select_related('order', 'perfume').order_by('-id')
    serializer_class = OrderItemSerializer


class PerfumeGalleryViewSet(
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    mixins.DestroyModelMixin,
    GenericViewSet,
):
    queryset = PerfumeGallery.objects.select_related('perfume', 'perfume__brand').order_by('-id')
    serializer_class = PerfumeGallerySerializer
