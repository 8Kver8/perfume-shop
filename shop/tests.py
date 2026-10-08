from django.test import TestCase
from model_bakery import baker
from rest_framework.test import APIClient

from shop.models import Brand


class BrandViewsetTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_get_list(self):
        brand = baker.make('shop.Brand')
        data = self.client.get('/api/brands/').json()
        assert brand.name == data[0]['name']
        assert brand.id == data[0]['id']
        assert len(data) == 1

    def test_create_brand(self):
        r = self.client.post('/api/brands/', {'name': 'Byredo', 'country': 'Швеция'})
        assert len(Brand.objects.all()) == 1
        assert Brand.objects.filter(id=r.json()['id']).first().name == 'Byredo'

    def test_delete_brand(self):
        brands = baker.make('shop.Brand', 10)
        assert len(self.client.get('/api/brands/').json()) == 10
        brand_id_to_delete = brands[3].id
        self.client.delete(f'/api/brands/{brand_id_to_delete}/')
        data = self.client.get('/api/brands/').json()
        assert len(data) == 9
        assert brand_id_to_delete not in [i['id'] for i in data]

    def test_update_brand(self):
        brands = baker.make('shop.Brand', 10)
        brand = brands[2]
        assert self.client.put(f'/api/brands/{brand.id}/', {'name': 'Dior', 'country': 'Франция'}).status_code == 200
        brand.refresh_from_db()
        assert brand.name == 'Dior'
