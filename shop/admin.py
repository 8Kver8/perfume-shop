from django.contrib import admin
from shop.models import Brand, Category, Order, OrderItem, Perfume, PerfumeGallery, Profile


class PerfumeGalleryInline(admin.TabularInline):
    model = PerfumeGallery
    extra = 1


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'role', 'name', 'phone']

    def has_add_permission(self, request):
        return False


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'country']


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'description']


@admin.register(Perfume)
class PerfumeAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'brand', 'category', 'volume_ml', 'price', 'stock_quantity']
    inlines = [PerfumeGalleryInline]


@admin.register(PerfumeGallery)
class PerfumeGalleryAdmin(admin.ModelAdmin):
    list_display = ['id', 'perfume', 'caption']


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'client', 'manager', 'status', 'total_price', 'tracking_number']


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['id', 'order', 'perfume', 'quantity', 'price_at_purchase']
