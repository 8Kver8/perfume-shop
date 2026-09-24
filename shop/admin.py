from django.contrib import admin
from shop.models import Brand, Category, Order, OrderItem, Perfume


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'country']


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'description']


@admin.register(Perfume)
class PerfumeAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'brand', 'category', 'volume_ml', 'price', 'stock_quantity']


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'status', 'total_price']


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['id', 'order', 'perfume', 'quantity', 'price_at_purchase']
