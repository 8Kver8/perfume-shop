import io
import time
from decimal import Decimal, InvalidOperation

import pyotp
from django.contrib.auth import authenticate, login as django_login, logout as django_logout
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Avg, Count, Max, Min, Q, Sum
from django.http import FileResponse
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from openpyxl import Workbook
from rest_framework import mixins, serializers
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet

from shop.models import Brand, Category, Order, OrderItem, Perfume, PerfumeGallery, Profile
from shop.permissions import (
    AdminWrites,
    CatalogManagerWrites,
    IsAdminOrManager,
    OrderEditor,
    TotpRequired,
    is_manager,
)
from shop.serializers import (
    BrandSerializer,
    CategorySerializer,
    CheckoutSerializer,
    OrderItemSerializer,
    OrderSerializer,
    PerfumeGallerySerializer,
    PerfumeSerializer,
    UserSerializer,
)


class StandardPagination(PageNumberPagination):
    page_size = 12


def parse_int_param(request, name, positive=False):
    raw = request.query_params.get(name)
    if raw is None or raw == '':
        return None
    try:
        val = int(raw)
        if positive and val <= 0:
            raise ValueError
    except ValueError:
        raise ValidationError({name: 'Укажите корректное целое число.'})
    return val


def parse_decimal_param(request, name):
    raw = request.query_params.get(name)
    if raw is None or raw == '':
        return None
    try:
        return Decimal(raw)
    except InvalidOperation:
        raise ValidationError({name: 'Укажите корректное число.'})


class UserViewSet(
    mixins.ListModelMixin,
    GenericViewSet,
):
    queryset = User.objects.select_related('profile').order_by('id')
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        if not self.request.user.is_superuser:
            return qs.filter(id=self.request.user.id)
        role = parse_int_param(self.request, 'role')
        if role is not None:
            qs = qs.filter(profile__role=role)
        return qs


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
    pagination_class = StandardPagination
    permission_classes = [AdminWrites, TotpRequired]

    def get_queryset(self):
        qs = super().get_queryset()
        name = self.request.query_params.get('name')
        country = self.request.query_params.get('country')
        if name:
            qs = qs.filter(name__icontains=name)
        if country:
            qs = qs.filter(country__icontains=country)
        return qs

    @action(detail=False, methods=['GET'], url_path='options')
    def get_options(self, request, *args, **kwargs):
        return Response(list(Brand.objects.order_by('name').values('id', 'name')))

    class StatsSerializer(serializers.Serializer):
        total = serializers.IntegerField()
        with_logo = serializers.IntegerField()

    @action(detail=False, methods=['GET'], url_path='stats')
    def get_stats(self, request, *args, **kwargs):
        stats = self.get_queryset().aggregate(
            total=Count('id'),
            with_logo=Count('id', filter=Q(logo__isnull=False) & ~Q(logo='')),
        )
        serializer = self.StatsSerializer(instance=stats)
        return Response(serializer.data)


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
    pagination_class = StandardPagination
    permission_classes = [AdminWrites, TotpRequired]

    def get_queryset(self):
        qs = super().get_queryset()
        name = self.request.query_params.get('name')
        description = self.request.query_params.get('description')
        if name:
            qs = qs.filter(name__icontains=name)
        if description:
            qs = qs.filter(description__icontains=description)
        return qs

    @action(detail=False, methods=['GET'], url_path='options')
    def get_options(self, request, *args, **kwargs):
        return Response(list(Category.objects.order_by('name').values('id', 'name')))

    class StatsSerializer(serializers.Serializer):
        total = serializers.IntegerField()
        with_picture = serializers.IntegerField()

    @action(detail=False, methods=['GET'], url_path='stats')
    def get_stats(self, request, *args, **kwargs):
        stats = self.get_queryset().aggregate(
            total=Count('id'),
            with_picture=Count('id', filter=Q(picture__isnull=False) & ~Q(picture='')),
        )
        serializer = self.StatsSerializer(instance=stats)
        return Response(serializer.data)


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
    pagination_class = StandardPagination
    permission_classes = [CatalogManagerWrites, TotpRequired]

    def get_queryset(self):
        qs = super().get_queryset()
        name = self.request.query_params.get('name')
        description = self.request.query_params.get('description')
        brand = parse_int_param(self.request, 'brand', positive=True)
        category = parse_int_param(self.request, 'category', positive=True)
        volume_ml = parse_int_param(self.request, 'volume_ml')
        price_min = parse_decimal_param(self.request, 'price_min')
        price_max = parse_decimal_param(self.request, 'price_max')
        stock_min = parse_int_param(self.request, 'stock_min')
        stock_max = parse_int_param(self.request, 'stock_max')

        if name:
            qs = qs.filter(name__icontains=name)
        if description:
            qs = qs.filter(description__icontains=description)
        if brand is not None:
            qs = qs.filter(brand_id=brand)
        if category is not None:
            qs = qs.filter(category_id=category)
        if volume_ml is not None:
            qs = qs.filter(volume_ml=volume_ml)
        if price_min is not None:
            qs = qs.filter(price__gte=price_min)
        if price_max is not None:
            qs = qs.filter(price__lte=price_max)
        if stock_min is not None:
            qs = qs.filter(stock_quantity__gte=stock_min)
        if stock_max is not None:
            qs = qs.filter(stock_quantity__lte=stock_max)
        return qs

    class StatsSerializer(serializers.Serializer):
        total = serializers.IntegerField()
        average_price = serializers.FloatField(allow_null=True)
        min_price = serializers.DecimalField(max_digits=10, decimal_places=2, allow_null=True)
        max_price = serializers.DecimalField(max_digits=10, decimal_places=2, allow_null=True)
        out_of_stock = serializers.IntegerField()

    @action(detail=False, methods=['GET'], url_path='stats')
    def get_stats(self, request, *args, **kwargs):
        stats = self.get_queryset().aggregate(
            total=Count('id'),
            average_price=Avg('price'),
            min_price=Min('price'),
            max_price=Max('price'),
            out_of_stock=Count('id', filter=Q(stock_quantity__lte=0)),
        )
        serializer = self.StatsSerializer(instance=stats)
        return Response(serializer.data)

    @action(detail=False, methods=['GET'], url_path='options')
    def get_options(self, request, *args, **kwargs):
        qs = Perfume.objects.order_by('name')
        q = request.query_params.get('q', '').strip()
        if q:
            if q.isdigit():
                qs = qs.filter(Q(id=int(q)) | Q(name__icontains=q))
            else:
                qs = qs.filter(name__icontains=q)
        return Response(list(qs.values('id', 'name', 'price')[:10]))

    @action(detail=False, methods=['GET'], url_path='generate-excel')
    def generate_excel(self, request, *args, **kwargs):
        if not request.user.is_superuser:
            raise PermissionDenied()
        wb = Workbook()
        ws = wb.active
        ws.title = 'Парфюмерия'
        ws.append(['ID', 'Название', 'Бренд', 'Категория', 'Объём (мл)', 'Цена, ₽', 'Остаток'])
        for perfume in self.get_queryset():
            ws.append([
                perfume.id,
                perfume.name,
                perfume.brand.name if perfume.brand else '',
                perfume.category.name if perfume.category else '',
                perfume.volume_ml,
                perfume.price,
                perfume.stock_quantity,
            ])
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        return FileResponse(buffer, as_attachment=True, filename='perfumes.xlsx')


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
    pagination_class = StandardPagination
    permission_classes = [CatalogManagerWrites, TotpRequired]

    def get_queryset(self):
        qs = super().get_queryset()
        perfume = parse_int_param(self.request, 'perfume', positive=True)
        perfume_name = self.request.query_params.get('perfume_name')
        caption = self.request.query_params.get('caption')
        if perfume is not None:
            qs = qs.filter(perfume_id=perfume)
        if perfume_name:
            qs = qs.filter(perfume__name__icontains=perfume_name)
        if caption:
            qs = qs.filter(caption__icontains=caption)
        return qs

    class StatsSerializer(serializers.Serializer):
        total = serializers.IntegerField()
        perfumes_with_gallery = serializers.IntegerField()

    @action(detail=False, methods=['GET'], url_path='stats')
    def get_stats(self, request, *args, **kwargs):
        stats = self.get_queryset().aggregate(
            total=Count('id'),
            perfumes_with_gallery=Count('perfume', distinct=True),
        )
        serializer = self.StatsSerializer(instance=stats)
        return Response(serializer.data)


class OrderViewSet(
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    mixins.DestroyModelMixin,
    GenericViewSet,
):
    queryset = Order.objects.select_related('client__profile', 'manager').prefetch_related('items__perfume')
    serializer_class = OrderSerializer
    pagination_class = StandardPagination
    permission_classes = [AdminWrites, TotpRequired]

    def get_permissions(self):
        if self.action in ('update', 'partial_update'):
            return [OrderEditor(), TotpRequired()]
        return super().get_permissions()

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if is_manager(user):
            qs = qs.filter(manager=user)
        elif not user.is_superuser:
            qs = qs.filter(client=user)

        order_id = parse_int_param(self.request, 'id', positive=True)
        status_val = self.request.query_params.get('status')
        client_id = parse_int_param(self.request, 'client', positive=True)
        client_username = self.request.query_params.get('client_username')
        manager_username = self.request.query_params.get('manager_username')
        perfume_name = self.request.query_params.get('perfume_name')
        delivery_address = self.request.query_params.get('delivery_address')
        tracking_number = self.request.query_params.get('tracking_number')
        comment = self.request.query_params.get('comment')
        price_min = parse_decimal_param(self.request, 'price_min')
        price_max = parse_decimal_param(self.request, 'price_max')

        if order_id is not None:
            qs = qs.filter(id=order_id)
        if status_val:
            qs = qs.filter(status=status_val)
        if client_id is not None and user.is_superuser:
            qs = qs.filter(client_id=client_id)
        if client_username:
            qs = qs.filter(client__username__icontains=client_username)
        if manager_username:
            qs = qs.filter(manager__username__icontains=manager_username)
        if perfume_name:
            matching_orders = OrderItem.objects.filter(perfume__name__icontains=perfume_name).values('order_id')
            qs = qs.filter(id__in=matching_orders)
        if delivery_address:
            qs = qs.filter(delivery_address__icontains=delivery_address)
        if tracking_number:
            qs = qs.filter(tracking_number__icontains=tracking_number)
        if comment:
            qs = qs.filter(comment__icontains=comment)
        if price_min is not None:
            qs = qs.filter(total_price__gte=price_min)
        if price_max is not None:
            qs = qs.filter(total_price__lte=price_max)

        return qs.order_by('-id')

    @action(detail=False, methods=['POST'], permission_classes=[IsAuthenticated])
    def checkout(self, request, *args, **kwargs):
        if request.user.is_superuser or is_manager(request.user):
            raise PermissionDenied('Оформить заказ может только клиент.')
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        quantities = {}
        for item in data['items']:
            pid = item['perfume']
            quantities[pid] = quantities.get(pid, 0) + item['quantity']

        with transaction.atomic():
            default_manager = User.objects.filter(profile__role=Profile.Role.manager).order_by('id').first()
            order = Order.objects.create(
                client=request.user,
                manager=default_manager,
                status=Order.Status.created,
                delivery_address=data['delivery_address'],
                comment=data.get('comment', ''),
            )
            total = Decimal('0.00')
            for perfume_id, quantity in sorted(quantities.items()):
                perfume = Perfume.objects.select_for_update().filter(pk=perfume_id).first()
                if perfume is None:
                    raise ValidationError({'items': 'Один из ароматов больше недоступен.'})
                if perfume.stock_quantity < quantity:
                    raise ValidationError({'items': f'Недостаточно флаконов на складе: {perfume.name}.'})
                perfume.stock_quantity -= quantity
                perfume.save(update_fields=['stock_quantity'])
                OrderItem.objects.create(
                    order=order,
                    perfume=perfume,
                    quantity=quantity,
                    price_at_purchase=perfume.price,
                )
                total += perfume.price * quantity

            order.total_price = total
            order.save(update_fields=['total_price'])

        return Response({'id': order.id, 'total_price': order.total_price}, status=201)

    @action(detail=False, methods=['GET'], url_path='options')
    def get_options(self, request, *args, **kwargs):
        qs = self.get_queryset().order_by('-id')
        q = request.query_params.get('q', '').strip()
        if q and q.isdigit():
            qs = qs.filter(id__startswith=q)
        return Response(list(qs.values('id')[:10]))

    class StatsSerializer(serializers.Serializer):
        total = serializers.IntegerField()
        average_total = serializers.FloatField(allow_null=True)
        paid = serializers.IntegerField()
        shipped = serializers.IntegerField()
        delivered = serializers.IntegerField()
        cancelled = serializers.IntegerField()

    @action(detail=False, methods=['GET'], url_path='stats')
    def get_stats(self, request, *args, **kwargs):
        stats = self.get_queryset().aggregate(
            total=Count('id'),
            average_total=Avg('total_price'),
            paid=Count('id', filter=Q(status=Order.Status.paid)),
            shipped=Count('id', filter=Q(status=Order.Status.shipped)),
            delivered=Count('id', filter=Q(status=Order.Status.delivered)),
            cancelled=Count('id', filter=Q(status=Order.Status.cancelled)),
        )
        serializer = self.StatsSerializer(instance=stats)
        return Response(serializer.data)


class OrderItemViewSet(
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    mixins.DestroyModelMixin,
    GenericViewSet,
):
    queryset = OrderItem.objects.select_related('order', 'order__client', 'perfume').order_by('-id')
    serializer_class = OrderItemSerializer
    pagination_class = StandardPagination
    permission_classes = [AdminWrites, TotpRequired]

    def _sync_order_total(self, order):
        if not order:
            return
        total = sum((i.quantity * i.price_at_purchase for i in order.items.all()), Decimal('0.00'))
        order.total_price = total
        order.save(update_fields=['total_price'])

    def perform_create(self, serializer):
        item = serializer.save()
        self._sync_order_total(item.order)

    def perform_update(self, serializer):
        old_order = serializer.instance.order
        item = serializer.save()
        if old_order and old_order.id != item.order_id:
            self._sync_order_total(old_order)
        self._sync_order_total(item.order)

    def perform_destroy(self, instance):
        order = instance.order
        instance.delete()
        self._sync_order_total(order)

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if is_manager(user):
            qs = qs.filter(order__manager=user)
        elif not user.is_superuser:
            qs = qs.filter(order__client=user)

        order_id = parse_int_param(self.request, 'order', positive=True)
        client_username = self.request.query_params.get('client_username')
        perfume_name = self.request.query_params.get('perfume_name')
        quantity_min = parse_int_param(self.request, 'quantity_min')
        quantity_max = parse_int_param(self.request, 'quantity_max')
        price_min = parse_decimal_param(self.request, 'price_min')
        price_max = parse_decimal_param(self.request, 'price_max')

        if order_id is not None:
            qs = qs.filter(order_id=order_id)
        if client_username:
            qs = qs.filter(order__client__username__icontains=client_username)
        if perfume_name:
            qs = qs.filter(perfume__name__icontains=perfume_name)
        if quantity_min is not None:
            qs = qs.filter(quantity__gte=quantity_min)
        if quantity_max is not None:
            qs = qs.filter(quantity__lte=quantity_max)
        if price_min is not None:
            qs = qs.filter(price_at_purchase__gte=price_min)
        if price_max is not None:
            qs = qs.filter(price_at_purchase__lte=price_max)
        return qs

    class StatsSerializer(serializers.Serializer):
        total = serializers.IntegerField()
        total_quantity = serializers.IntegerField()

    @action(detail=False, methods=['GET'], url_path='stats')
    def get_stats(self, request, *args, **kwargs):
        stats = self.get_queryset().aggregate(
            total=Count('id'),
            total_quantity=Sum('quantity', default=0),
        )
        serializer = self.StatsSerializer(instance=stats)
        return Response(serializer.data)


class ProfileViewSet(GenericViewSet):
    queryset = User.objects.all()

    @method_decorator(ensure_csrf_cookie)
    @action(detail=False, url_path='me', methods=['GET'])
    def get_me(self, request, *args, **kwargs):
        user = request.user
        data = {'is_authenticated': user.is_authenticated}
        if user.is_authenticated:
            profile = getattr(user, 'profile', None)
            totp_timeout = request.session.get('totp_timeout', 0)
            totp_active = bool(request.session.get('totp_activated', False) and totp_timeout > time.time())
            data.update({
                'id': user.id,
                'username': user.username,
                'role': profile.role if profile else Profile.Role.client,
                'is_superuser': user.is_superuser,
                'totp_active': totp_active,
            })
        return Response(data=data)

    @action(detail=False, url_path='login', methods=['POST'])
    def login(self, request, *args, **kwargs):
        username = request.data.get('username', '')
        password = request.data.get('password', '')
        user = authenticate(username=username, password=password)
        if user is None:
            return Response({'success': False}, status=403)
        django_login(request, user)
        return Response({'success': True})

    @action(detail=False, url_path='logout', methods=['POST'])
    def logout(self, request, *args, **kwargs):
        django_logout(request)
        return Response({'success': True})

    @action(detail=False, url_path='refresh-totp', methods=['POST'], permission_classes=[IsAdminOrManager])
    def refresh_totp(self, request, *args, **kwargs):
        profile = request.user.profile
        random_str = pyotp.random_base32()
        profile.totp_key = random_str
        profile.save(update_fields=['totp_key'])
        request.session['totp_activated'] = False
        request.session['totp_timeout'] = 0

        k = pyotp.totp.TOTP(profile.totp_key)
        url = k.provisioning_uri(name=request.user.username, issuer_name='PerfumeShop')
        return Response({'url': url})

    @action(detail=False, url_path='validate-totp', methods=['POST'], permission_classes=[IsAdminOrManager])
    def validate_totp(self, request, *args, **kwargs):
        class InnerSerializer(serializers.Serializer):
            key = serializers.CharField()

        serializer = InnerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        totp_key = request.user.profile.totp_key
        k = pyotp.totp.TOTP(totp_key) if totp_key else None
        if k and k.verify(serializer.validated_data['key']):
            request.session['totp_activated'] = True
            request.session['totp_timeout'] = time.time() + 60
            return Response({'status': 'ok'})

        request.session['totp_activated'] = False
        request.session['totp_timeout'] = 0
        return Response({'status': 'restricted'})
