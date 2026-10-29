from rest_framework import serializers
from shop.models import Brand, Category, Order, OrderItem, Perfume, PerfumeGallery


class BrandSerializer(serializers.ModelSerializer):
    class Meta:
        model = Brand
        fields = '__all__'


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = '__all__'


class PerfumeGallerySerializer(serializers.ModelSerializer):
    perfume_name = serializers.CharField(source='perfume.name', read_only=True)
    brand_name = serializers.CharField(source='perfume.brand.name', read_only=True)

    class Meta:
        model = PerfumeGallery
        fields = '__all__'


class PerfumeSerializer(serializers.ModelSerializer):
    gallery = PerfumeGallerySerializer(many=True, read_only=True)
    brand_name = serializers.CharField(source='brand.name', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True, default='')

    class Meta:
        model = Perfume
        fields = '__all__'


class OrderItemSerializer(serializers.ModelSerializer):
    perfume_name = serializers.CharField(source='perfume.name', read_only=True)

    class Meta:
        model = OrderItem
        fields = '__all__'


class OrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = '__all__'
