from django.contrib.auth.models import User
from rest_framework import serializers
from shop.models import Brand, Category, Order, OrderItem, Perfume, PerfumeGallery
from shop.permissions import is_manager


class UserSerializer(serializers.ModelSerializer):
    role = serializers.IntegerField(source='profile.role', read_only=True, default=0)

    class Meta:
        model = User
        fields = ['id', 'username', 'role']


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


class CheckoutItemSerializer(serializers.Serializer):
    perfume = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1)


class CheckoutSerializer(serializers.Serializer):
    delivery_address = serializers.CharField()
    comment = serializers.CharField(required=False, allow_blank=True, default='')
    items = CheckoutItemSerializer(many=True, allow_empty=False)


class OrderLineSerializer(serializers.ModelSerializer):
    perfume_name = serializers.CharField(source='perfume.name', read_only=True, default='Товар удалён')

    class Meta:
        model = OrderItem
        fields = ['id', 'perfume', 'perfume_name', 'quantity', 'price_at_purchase']


class OrderItemSerializer(serializers.ModelSerializer):
    client_username = serializers.CharField(source='order.client.username', read_only=True, default='')
    perfume_name = serializers.CharField(source='perfume.name', read_only=True)
    quantity = serializers.IntegerField(min_value=1, default=1)

    class Meta:
        model = OrderItem
        fields = '__all__'


class OrderSerializer(serializers.ModelSerializer):
    order_lines = OrderLineSerializer(source='items', many=True, read_only=True)
    client_username = serializers.CharField(source='client.username', read_only=True, default='')
    client_phone = serializers.CharField(source='client.profile.phone', read_only=True, default='')
    manager_username = serializers.CharField(source='manager.username', read_only=True, default='')

    def validate(self, attrs):
        request = self.context.get('request')
        user = request.user if request else None
        if user and not user.is_superuser:
            allowed_fields = {'status', 'tracking_number', 'delivery_address', 'comment'}
            extra = set(self.initial_data) - allowed_fields
            if extra:
                raise serializers.ValidationError('Менеджер может изменять только статус, трек-номер, адрес доставки и комментарий заказа.')
        manager = attrs.get('manager')
        if manager and (not self.instance or manager.id != self.instance.manager_id) and not is_manager(manager):
            raise serializers.ValidationError({'manager': 'Выберите пользователя с ролью «Менеджер».'})
        return attrs

    def create(self, validated_data):
        request = self.context.get('request')
        if request and request.user.is_authenticated and not validated_data.get('client'):
            validated_data['client'] = request.user
        return super().create(validated_data)

    class Meta:
        model = Order
        fields = '__all__'
        read_only_fields = ['total_price']
