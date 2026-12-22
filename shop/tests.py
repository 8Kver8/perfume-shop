import io
import tempfile
from decimal import Decimal
from unittest.mock import patch

import pyotp
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from model_bakery import baker
from openpyxl import load_workbook
from rest_framework.test import APIClient

from shop.models import Brand, Category, Order, OrderItem, Perfume, PerfumeGallery, Profile

User = get_user_model()


def make_test_image(name='test.gif'):
    content = (
        b'GIF87a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00'
        b'\xff\xff\xff!\xf9\x04\x01\x00\x00\x00\x00,'
        b'\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;'
    )
    return SimpleUploadedFile(name, content, content_type='image/gif')


class BaseTestCase(TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        override = override_settings(MEDIA_ROOT=tmp.name)
        override.enable()
        self.addCleanup(override.disable)
        self.client = APIClient()

    def login_as(self, user):
        self.client.force_authenticate(user=user)
        self.client.force_login(user)

    def make_role_user(self, username, role=Profile.Role.client, is_superuser=False):
        user = baker.make(User, username=username, is_superuser=is_superuser)
        if not is_superuser:
            user.profile.role = role
            user.profile.save(update_fields=['role'])
        return user

    def confirm_totp(self):
        r = self.client.post('/api/profile/refresh-totp/')
        assert r.status_code == 200
        totp = pyotp.parse_uri(r.json()['url'])
        v = self.client.post('/api/profile/validate-totp/', {'key': totp.now()}, format='json')
        assert v.status_code == 200
        assert v.json()['status'] == 'ok'


class BrandViewsetTestCase(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.admin = baker.make(User, is_superuser=True)
        self.login_as(self.admin)
        self.confirm_totp()

    def test_get_list(self):
        brand = baker.make('shop.Brand')
        data = self.client.get('/api/brands/').json()['results']
        assert brand.name == data[0]['name']
        assert brand.id == data[0]['id']
        assert len(data) == 1

    def test_create_brand(self):
        r = self.client.post('/api/brands/', {'name': 'Byredo', 'country': 'Швеция'})
        assert r.status_code == 201
        new_brand = Brand.objects.filter(id=r.json()['id']).first()
        assert new_brand.name == 'Byredo'
        assert new_brand.country == 'Швеция'

    def test_delete_brand(self):
        brands = baker.make('shop.Brand', 10)
        assert len(self.client.get('/api/brands/').json()['results']) == 10
        brand_id_to_delete = brands[3].id
        assert self.client.delete(f'/api/brands/{brand_id_to_delete}/').status_code == 204
        data = self.client.get('/api/brands/').json()['results']
        assert len(data) == 9
        assert brand_id_to_delete not in [i['id'] for i in data]

    def test_update_brand(self):
        brands = baker.make('shop.Brand', 10)
        brand = brands[2]
        assert self.client.put(f'/api/brands/{brand.id}/', {'name': 'Dior', 'country': 'Франция'}).status_code == 200
        brand.refresh_from_db()
        assert brand.name == 'Dior'


class CategoryViewsetTestCase(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.admin = baker.make(User, is_superuser=True)
        self.login_as(self.admin)
        self.confirm_totp()

    def test_get_list(self):
        category = baker.make('shop.Category')
        data = self.client.get('/api/categories/').json()['results']
        assert category.name == data[0]['name']
        assert category.id == data[0]['id']
        assert len(data) == 1

    def test_create_category(self):
        r = self.client.post('/api/categories/', {'name': 'Восточные', 'description': 'Амбра'})
        assert r.status_code == 201
        new_cat = Category.objects.filter(id=r.json()['id']).first()
        assert new_cat.name == 'Восточные'

    def test_delete_category(self):
        categories = baker.make('shop.Category', 10)
        cat_id_to_delete = categories[3].id
        assert self.client.delete(f'/api/categories/{cat_id_to_delete}/').status_code == 204
        data = self.client.get('/api/categories/').json()['results']
        assert len(data) == 9
        assert cat_id_to_delete not in [i['id'] for i in data]

    def test_update_category(self):
        categories = baker.make('shop.Category', 10)
        category = categories[2]
        assert self.client.put(f'/api/categories/{category.id}/', {'name': 'Цветочные', 'description': 'Роза'}).status_code == 200
        category.refresh_from_db()
        assert category.name == 'Цветочные'


class PerfumeViewsetTestCase(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.admin = baker.make(User, is_superuser=True)
        self.login_as(self.admin)
        self.confirm_totp()

    def test_get_list(self):
        brand = baker.make('shop.Brand')
        category = baker.make('shop.Category')
        perfume = baker.make('shop.Perfume', brand=brand, category=category)
        data = self.client.get('/api/perfumes/').json()['results']
        assert perfume.name == data[0]['name']
        assert perfume.brand.id == data[0]['brand']
        assert len(data) == 1

    def test_create_perfume(self):
        brand = baker.make('shop.Brand')
        category = baker.make('shop.Category')
        r = self.client.post('/api/perfumes/', {
            'brand': brand.id, 'category': category.id, 'name': 'Oud Wood',
            'volume_ml': 50, 'price': '18000.00', 'stock_quantity': 8,
        })
        assert r.status_code == 201
        new_perfume = Perfume.objects.filter(id=r.json()['id']).first()
        assert new_perfume.name == 'Oud Wood'

    def test_delete_perfume(self):
        perfumes = baker.make('shop.Perfume', 10, price=Decimal('5000.00'), stock_quantity=5)
        perfume_id_to_delete = perfumes[3].id
        assert self.client.delete(f'/api/perfumes/{perfume_id_to_delete}/').status_code == 204
        data = self.client.get('/api/perfumes/').json()['results']
        assert len(data) == 9
        assert perfume_id_to_delete not in [i['id'] for i in data]

    def test_update_perfume(self):
        perfumes = baker.make('shop.Perfume', 10, price=Decimal('5000.00'), stock_quantity=5)
        perfume = perfumes[2]
        assert self.client.put(f'/api/perfumes/{perfume.id}/', {
            'brand': perfume.brand_id, 'name': 'Santal 33',
            'volume_ml': 100, 'price': '21000.00', 'stock_quantity': 4,
        }).status_code == 200
        perfume.refresh_from_db()
        assert perfume.name == 'Santal 33'


class PerfumeGalleryViewsetTestCase(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.admin = baker.make(User, is_superuser=True)
        self.login_as(self.admin)
        self.confirm_totp()

    def test_get_list(self):
        perfume = baker.make('shop.Perfume')
        photo = baker.make('shop.PerfumeGallery', perfume=perfume, image=make_test_image('g0.gif'), caption='Флакон')
        data = self.client.get('/api/gallery/').json()['results']
        assert photo.id == data[0]['id']
        assert photo.caption == data[0]['caption']

    def test_create_gallery_photo(self):
        perfume = baker.make('shop.Perfume')
        r = self.client.post('/api/gallery/', {
            'perfume': perfume.id, 'image': make_test_image('c.gif'), 'caption': 'Крупный план',
        }, format='multipart')
        assert r.status_code == 201
        assert PerfumeGallery.objects.filter(id=r.json()['id']).first().caption == 'Крупный план'

    def test_delete_gallery_photo(self):
        perfume = baker.make('shop.Perfume')
        photos = [baker.make('shop.PerfumeGallery', perfume=perfume, image=make_test_image(f'd{i}.gif')) for i in range(10)]
        photo_id = photos[3].id
        assert self.client.delete(f'/api/gallery/{photo_id}/').status_code == 204
        assert len(self.client.get('/api/gallery/').json()['results']) == 9

    def test_update_gallery_photo(self):
        perfume = baker.make('shop.Perfume')
        photo = baker.make('shop.PerfumeGallery', perfume=perfume, image=make_test_image('u.gif'), caption='Старая')
        assert self.client.patch(f'/api/gallery/{photo.id}/', {'caption': 'Новая'}).status_code == 200
        photo.refresh_from_db()
        assert photo.caption == 'Новая'


class OrderViewsetTestCase(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.admin = baker.make(User, is_superuser=True)
        self.login_as(self.admin)
        self.confirm_totp()

    def test_get_list(self):
        order = baker.make('shop.Order', client=self.admin)
        data = self.client.get('/api/orders/').json()['results']
        assert order.id == data[0]['id']
        assert len(data) == 1

    def test_create_order(self):
        buyer = self.make_role_user('ord_buyer', role=Profile.Role.client)
        manager = self.make_role_user('ord_manager', role=Profile.Role.manager)
        r = self.client.post('/api/orders/', {
            'client': buyer.id, 'manager': manager.id,
            'status': Order.Status.paid, 'delivery_address': 'ул. Байкальская, 10',
        })
        assert r.status_code == 201
        new_order = Order.objects.filter(id=r.json()['id']).first()
        assert new_order.client == buyer
        assert new_order.manager == manager

    def test_delete_order(self):
        orders = baker.make('shop.Order', 10, client=self.admin)
        order_id = orders[3].id
        assert self.client.delete(f'/api/orders/{order_id}/').status_code == 204
        assert len(self.client.get('/api/orders/').json()['results']) == 9

    def test_update_order(self):
        order = baker.make('shop.Order', client=self.admin)
        assert self.client.put(f'/api/orders/{order.id}/', {
            'status': Order.Status.shipped, 'tracking_number': 'ARM-555', 'delivery_address': 'ул. Лермонтова, 83',
        }).status_code == 200
        order.refresh_from_db()
        assert order.status == Order.Status.shipped
        assert order.tracking_number == 'ARM-555'


class OrderItemViewsetTestCase(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.admin = baker.make(User, is_superuser=True)
        self.login_as(self.admin)
        self.confirm_totp()

    def test_get_list(self):
        order = baker.make('shop.Order', client=self.admin)
        perfume = baker.make('shop.Perfume')
        item = baker.make('shop.OrderItem', order=order, perfume=perfume, quantity=1, price_at_purchase=Decimal('5000.00'))
        data = self.client.get('/api/order-items/').json()['results']
        assert item.id == data[0]['id']
        assert len(data) == 1

    def test_create_order_item(self):
        order = baker.make('shop.Order', client=self.admin, total_price=Decimal('0.00'))
        perfume = baker.make('shop.Perfume')
        r = self.client.post('/api/order-items/', {
            'order': order.id, 'perfume': perfume.id, 'quantity': 2, 'price_at_purchase': '5000.00',
        })
        assert r.status_code == 201
        order.refresh_from_db()
        assert order.total_price == Decimal('10000.00')

    def test_delete_order_item(self):
        order = baker.make('shop.Order', client=self.admin)
        items = baker.make('shop.OrderItem', 10, order=order, quantity=1, price_at_purchase=Decimal('1000.00'))
        item_id = items[3].id
        assert self.client.delete(f'/api/order-items/{item_id}/').status_code == 204
        assert len(self.client.get('/api/order-items/').json()['results']) == 9
        order.refresh_from_db()
        assert order.total_price == Decimal('9000.00')

    def test_update_order_item(self):
        order = baker.make('shop.Order', client=self.admin)
        item = baker.make('shop.OrderItem', order=order, quantity=1, price_at_purchase=Decimal('1000.00'))
        assert self.client.put(f'/api/order-items/{item.id}/', {
            'order': item.order_id, 'perfume': item.perfume_id, 'quantity': 3, 'price_at_purchase': '2000.00',
        }).status_code == 200
        order.refresh_from_db()
        assert order.total_price == Decimal('6000.00')


class AuthTotpAndRolesTestCase(BaseTestCase):
    def test_login_logout_and_anonymous_blocked(self):
        User.objects.create_user(username='buyer_login', password='StrongPassword_492!')
        for ep in ('brands', 'categories', 'perfumes', 'gallery', 'orders', 'order-items', 'users'):
            assert self.client.get(f'/api/{ep}/').status_code == 403
        assert self.client.get('/api/perfumes/stats/').status_code == 403
        assert self.client.get('/api/perfumes/generate-excel/').status_code == 403
        assert self.client.post('/api/orders/checkout/', {}, format='json').status_code == 403
        assert self.client.post('/api/brands/', {'name': 'X'}).status_code == 403
        assert self.client.post('/api/profile/refresh-totp/').status_code == 403

        assert self.client.post('/api/profile/login/', {'username': 'buyer_login', 'password': 'wrong'}, format='json').status_code == 403
        assert self.client.post('/api/profile/login/', {'username': 'buyer_login', 'password': 'StrongPassword_492!'}, format='json').status_code == 200
        assert self.client.get('/api/profile/me/').json()['is_authenticated'] is True
        assert self.client.post('/api/profile/logout/').status_code == 200
        assert self.client.get('/api/profile/me/').json()['is_authenticated'] is False

    def test_totp_protects_updates_and_expires(self):
        admin = baker.make(User, is_superuser=True)
        brand = baker.make(Brand, name='Dior', country='Франция')
        self.login_as(admin)

        assert self.client.post('/api/brands/', {'name': 'New'}, format='json').status_code == 201
        assert self.client.patch(f'/api/brands/{brand.id}/', {'country': 'Италия'}, format='json').status_code == 403
        assert self.client.put(f'/api/brands/{brand.id}/', {'name': 'Dior', 'country': 'Италия'}, format='json').status_code == 403

        r = self.client.post('/api/profile/refresh-totp/')
        totp = pyotp.parse_uri(r.json()['url'])
        assert self.client.post('/api/profile/validate-totp/', {'key': '000000'}, format='json').json()['status'] == 'restricted'

        with patch('time.time', return_value=1000):
            assert self.client.post('/api/profile/validate-totp/', {'key': totp.now()}, format='json').json()['status'] == 'ok'
        with patch('time.time', return_value=1030):
            assert self.client.get('/api/profile/me/').json()['totp_active'] is True
            assert self.client.patch(f'/api/brands/{brand.id}/', {'country': 'Италия'}, format='json').status_code == 200
        with patch('time.time', return_value=1061):
            assert self.client.get('/api/profile/me/').json()['totp_active'] is False
            assert self.client.patch(f'/api/brands/{brand.id}/', {'country': 'Франция'}, format='json').status_code == 403

    def test_checkout_creates_order_and_rolls_back_on_low_stock(self):
        mgr = self.make_role_user('chk_mgr', role=Profile.Role.manager)
        buyer = self.make_role_user('chk_buyer', role=Profile.Role.client)
        p1 = baker.make(Perfume, name='Rose', price='10000.00', stock_quantity=5)
        p2 = baker.make(Perfume, name='Oud', price='15000.00', stock_quantity=2)

        self.login_as(mgr)
        assert self.client.post('/api/orders/checkout/', {
            'delivery_address': 'x', 'items': [{'perfume': p1.id, 'quantity': 1}],
        }, format='json').status_code == 403

        self.login_as(buyer)
        r = self.client.post('/api/orders/checkout/', {
            'delivery_address': 'ул. Лермонтова, 83',
            'comment': 'Позвонить',
            'items': [
                {'perfume': p1.id, 'quantity': 2},
                {'perfume': p2.id, 'quantity': 1},
            ],
        }, format='json')
        assert r.status_code == 201
        order = Order.objects.get(id=r.json()['id'])
        assert order.client_id == buyer.id
        assert order.manager_id == mgr.id
        assert order.total_price == Decimal('35000.00')
        p1.refresh_from_db()
        p2.refresh_from_db()
        assert p1.stock_quantity == 3
        assert p2.stock_quantity == 1

        bad = self.client.post('/api/orders/checkout/', {
            'delivery_address': 'ул. Лермонтова, 83',
            'items': [
                {'perfume': p1.id, 'quantity': 1},
                {'perfume': p2.id, 'quantity': 99},
            ],
        }, format='json')
        assert bad.status_code == 400
        p1.refresh_from_db()
        assert p1.stock_quantity == 3
        assert Order.objects.count() == 1

    def test_roles_filters_stats_pagination_and_excel(self):
        admin = self.make_role_user('biz_admin', is_superuser=True)
        mgr1 = self.make_role_user('alpha_mgr', role=Profile.Role.manager)
        mgr2 = self.make_role_user('beta_mgr', role=Profile.Role.manager)
        buyer1 = self.make_role_user('anna_client', role=Profile.Role.client)
        buyer2 = self.make_role_user('boris_client', role=Profile.Role.client)

        b1 = baker.make(Brand, name='Hermes', country='Франция', logo=make_test_image('b1.gif'))
        b2 = baker.make(Brand, name='Xerjoff', country='Италия', logo=None)
        c1 = baker.make(Category, name='Цветочные', description='Роза и мёд')
        p1 = baker.make(Perfume, brand=b1, category=c1, name='Velvet Rose', description='Роза', volume_ml=50, price='10000.00', stock_quantity=5)
        p2 = baker.make(Perfume, brand=b2, category=None, name='Imperial Oud', description='Уд', volume_ml=100, price='20000.00', stock_quantity=0)
        o1 = baker.make(Order, client=buyer1, manager=mgr1, status=Order.Status.paid, total_price='10000.00', comment='Позвонить')
        o2 = baker.make(Order, client=buyer2, manager=mgr2, status=Order.Status.created, total_price='20000.00')
        baker.make(OrderItem, order=o1, perfume=p1, quantity=2, price_at_purchase='5000.00')

        self.login_as(buyer1)
        assert [o['id'] for o in self.client.get('/api/orders/').json()['results']] == [o1.id]
        assert self.client.get(f'/api/orders/{o2.id}/').status_code == 404
        assert self.client.post('/api/profile/refresh-totp/').status_code == 403

        self.login_as(mgr1)
        assert [o['id'] for o in self.client.get('/api/orders/').json()['results']] == [o1.id]
        self.confirm_totp()
        assert self.client.patch(f'/api/orders/{o1.id}/', {'status': Order.Status.shipped, 'tracking_number': 'TRK-5'}, format='json').status_code == 200
        assert self.client.patch(f'/api/orders/{o1.id}/', {'client': buyer2.id}, format='json').status_code == 400
        assert self.client.delete(f'/api/orders/{o1.id}/').status_code == 403

        self.login_as(admin)
        assert [b['id'] for b in self.client.get('/api/brands/', {'name': 'Hermes'}).json()['results']] == [b1.id]
        assert [p['id'] for p in self.client.get('/api/perfumes/', {'volume_ml': 50}).json()['results']] == [p1.id]
        assert [o['id'] for o in self.client.get('/api/orders/', {'client': buyer1.id, 'perfume_name': 'Rose', 'comment': 'Позвонить'}).json()['results']] == [o1.id]
        assert self.client.get('/api/perfumes/', {'price_min': 'abc'}).status_code == 400

        assert len(self.client.get('/api/brands/options/').json()) == 2
        assert len(self.client.get('/api/categories/options/').json()) == 1

        assert self.client.get('/api/brands/stats/').json() == {'total': 2, 'with_logo': 1}
        p_stats = self.client.get('/api/perfumes/stats/').json()
        assert p_stats['total'] == 2 and p_stats['out_of_stock'] == 1
        assert self.client.get('/api/orders/stats/').json()['shipped'] == 1
        assert self.client.get('/api/order-items/stats/').json() == {'total': 1, 'total_quantity': 2}

        for i in range(13):
            baker.make(Perfume, brand=b1, name=f'Page {i}', volume_ml=50, price='5000.00')
        p_page1 = self.client.get('/api/perfumes/', {'page': 1}).json()
        assert p_page1['count'] == 15
        assert len(p_page1['results']) == 12
        assert len(self.client.get('/api/perfumes/options/').json()) == 10

        resp = self.client.get('/api/perfumes/generate-excel/')
        assert resp.status_code == 200
        wb = load_workbook(io.BytesIO(b''.join(resp.streaming_content)))
        assert len(list(wb.active.iter_rows(values_only=True))) == 16
