from io import BytesIO
from itertools import product
from random import choice, randint, sample, shuffle

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand
from django.db import transaction
from faker import Faker
from PIL import Image, ImageDraw

from shop.models import Brand, Category, Order, OrderItem, Perfume, PerfumeGallery, Profile

BRANDS_DATA = [
    ('Dior', 'Франция'),
    ('Chanel', 'Франция'),
    ('Tom Ford', 'США'),
    ('Jo Malone', 'Великобритания'),
    ('Byredo', 'Швеция'),
    ('Creed', 'Франция'),
    ('Maison Francis Kurkdjian', 'Франция'),
    ('Xerjoff', 'Италия'),
    ('Amouage', 'Оман'),
    ('Gucci', 'Италия'),
    ('Guerlain', 'Франция'),
    ('Givenchy', 'Франция'),
    ('Yves Saint Laurent', 'Франция'),
    ('Prada', 'Италия'),
    ('Giorgio Armani', 'Италия'),
    ('Versace', 'Италия'),
    ('Hermes', 'Франция'),
    ('Diptyque', 'Франция'),
    ('Le Labo', 'США'),
    ('Kilian Paris', 'Франция'),
    ('Penhaligons', 'Великобритания'),
    ('Mancera', 'Франция'),
    ('Montale', 'Франция'),
    ('Nishane', 'Турция'),
    ('Parfums de Marly', 'Франция'),
    ('Initio Parfums Prives', 'Франция'),
    ('Acqua di Parma', 'Италия'),
    ('Bvlgari', 'Италия'),
    ('Narciso Rodriguez', 'США'),
    ('Memo Paris', 'Франция'),
]

CATEGORIES_DATA = [
    ('Древесные', 'Теплые композиции на основе кедра, сандала, ветивера и пачули.'),
    ('Восточные', 'Насыщенные ароматы с амброй, смолами, ванилью и специями.'),
    ('Цветочные', 'Букеты с нотами розы, жасмина, пиона, ириса и флердоранжа.'),
    ('Цитрусовые', 'Свежие и искристые ароматы бергамота, грейпфрута, нероли и юзу.'),
    ('Фужерные', 'Классические травянисто-ароматические композиции с лавандой и мхом.'),
    ('Шипровые', 'Контрастное сочетание бергамота, лабданума, пачули и дубового мха.'),
    ('Гурманские', 'Уютные сладкие аккорды ванили, бобов тонка, пралине и кофе.'),
    ('Акватические', 'Прозрачные морские и озоновые композиции с прохладным шлейфом.'),
    ('Кожаные', 'Характерные дымные и замшевые ароматы с нотами кожи и березы.'),
    ('Пряные', 'Яркие акценты кардамона, шафрана, розового перца и корицы.'),
    ('Мускусные', 'Чистые телесные композиции с белым мускусом и кашмераном.'),
    ('Пудровые', 'Мягкие бархатные ароматы с корнем ириса, фиалкой и гелиотропом.'),
]

ADJECTIVES = [
    'Velvet', 'Amber', 'Noir', 'Royal', 'Golden', 'Midnight',
    'Silky', 'Wild', 'Smoky', 'Pure', 'Imperial', 'Spiced',
    'White', 'Dark', 'Warm', 'Fresh', 'Mystic', 'Sacred',
]

MAIN_NOTES = [
    ('Oud', 'уда и ладана'),
    ('Rose', 'дамасской розы'),
    ('Santal', 'кремового сандала'),
    ('Bergamot', 'калабрийского бергамота'),
    ('Vanilla', 'мадагаскарской ванили'),
    ('Tobacco', 'листа табака и меда'),
    ('Cedar', 'атласского кедра'),
    ('Jasmine', 'ночного жасмина'),
    ('Iris', 'пудрового ириса'),
    ('Vetiver', 'дымного ветивера'),
    ('Musk', 'белого мускуса'),
    ('Patchouli', 'выдержанных пачули'),
    ('Fig', 'зеленого инжира'),
    ('Neroli', 'цветов нероли'),
    ('Saffron', 'красного шафрана'),
    ('Peony', 'розового пиона'),
    ('Tonka', 'бобов тонка'),
    ('Incense', 'церковного ладана'),
    ('Leather', 'мягкой замши и кожи'),
    ('Citrus', 'сицилийского лимона'),
]

CONCENTRATIONS = [
    'Eau de Parfum',
    'Eau de Toilette',
    'Extrait de Parfum',
    'Intense',
    'Elixir',
]

PALETTE = [
    (226, 206, 173),
    (216, 184, 146),
    (222, 205, 202),
    (204, 212, 206),
    (214, 211, 218),
    (228, 218, 195),
]


def save_placeholder(rel_path, idx):
    if default_storage.exists(rel_path):
        return rel_path
    img = Image.new('RGB', (480, 360), (244, 240, 237))
    draw = ImageDraw.Draw(img)
    tone = PALETTE[idx % len(PALETTE)]
    draw.rounded_rectangle([215, 58, 265, 102], radius=6, fill=(38, 34, 36))
    draw.rectangle([226, 102, 254, 118], fill=(205, 200, 194), outline=(45, 40, 42), width=2)
    draw.rounded_rectangle([168, 118, 312, 306], radius=14, fill=(255, 255, 255), outline=(45, 40, 42), width=2)
    draw.rounded_rectangle([178, 144, 302, 296], radius=8, fill=tone)
    draw.rectangle([200, 182, 280, 244], fill=(253, 252, 250), outline=(216, 210, 206), width=2)
    draw.line([214, 206, 266, 206], fill=(45, 40, 42), width=2)
    draw.line([222, 222, 258, 222], fill=(135, 128, 130), width=2)
    buf = BytesIO()
    img.save(buf, format='JPEG', quality=90)
    default_storage.save(rel_path, ContentFile(buf.getvalue()))
    return rel_path


class Command(BaseCommand):
    def handle(self, *args, **options):
        fake = Faker(['ru_RU'])

        brand_imgs = [save_placeholder(f'generated/brand_{i}.jpg', i) for i in range(1, 13)]
        cat_imgs = [save_placeholder(f'generated/cat_{i}.jpg', i + 2) for i in range(1, 13)]
        bottle_imgs = [save_placeholder(f'generated/bottle_{i}.jpg', i + 4) for i in range(1, 17)]
        gal_imgs = [save_placeholder(f'generated/gallery_{i}.jpg', i + 1) for i in range(1, 17)]

        with transaction.atomic():
            OrderItem.objects.all().delete()
            Order.objects.all().delete()
            PerfumeGallery.objects.all().delete()
            Perfume.objects.all().delete()
            Category.objects.all().delete()
            Brand.objects.all().delete()
            User.objects.filter(username__startswith='buyer_', is_superuser=False).delete()
            User.objects.filter(username__startswith='manager_', is_superuser=False).delete()

        demo_client, _ = User.objects.get_or_create(username='client1', defaults={'email': 'client1@aroma.ru'})
        demo_client.set_password('ClientPass123!')
        demo_client.save()
        demo_client.profile.name = 'Анна Смирнова'
        demo_client.profile.phone = '+79140001122'
        demo_client.profile.role = Profile.Role.client
        demo_client.profile.save()

        managers_spec = [
            ('manager1', 'manager1@aroma.ru', 'Дмитрий Волков', '+79140003344'),
            ('manager2', 'manager2@aroma.ru', 'Елена Соколова', '+79140003355'),
            ('manager3', 'manager3@aroma.ru', 'Алексей Морозов', '+79140003366'),
        ]
        managers = []
        for uname, email, full_name, phone in managers_spec:
            m_user, _ = User.objects.get_or_create(username=uname, defaults={'email': email})
            m_user.set_password('ManagerPass123!')
            m_user.save()
            m_user.profile.name = full_name
            m_user.profile.phone = phone
            m_user.profile.role = Profile.Role.manager
            m_user.profile.save()
            managers.append(m_user)
        demo_manager = managers[0]

        clients = [demo_client]
        with transaction.atomic():
            for i in range(1, 121):
                uname = f'buyer_{i}'
                u = User(username=uname, email=f'{uname}@example.com')
                u.set_unusable_password()
                u.save()
                p = u.profile
                p.name = fake.name()
                p.phone = f'+79{fake.random_number(digits=9, fix_len=True)}'
                p.role = Profile.Role.client
                p.save()
                clients.append(u)

        brands = Brand.objects.bulk_create([
            Brand(name=name, country=country, logo=brand_imgs[idx % len(brand_imgs)])
            for idx, (name, country) in enumerate(BRANDS_DATA)
        ])

        categories = Category.objects.bulk_create([
            Category(name=name, description=desc, picture=cat_imgs[idx % len(cat_imgs)])
            for idx, (name, desc) in enumerate(CATEGORIES_DATA)
        ])

        combos = list(product(ADJECTIVES, MAIN_NOTES, CONCENTRATIONS))
        shuffle(combos)
        selected_combos = combos[:1000]

        perfumes = Perfume.objects.bulk_create([
            Perfume(
                brand=brands[idx % len(brands)],
                category=categories[idx % len(categories)],
                name=f'{adj} {note_en} {conc}',
                description=f'Композиция с акцентом {note_ru}. Дом {brands[idx % len(brands)].name}, семейство «{categories[idx % len(categories)].name}».',
                volume_ml=choice([30, 50, 75, 100]),
                price=randint(3900, 29500),
                stock_quantity=randint(0, 80),
                bottle_image=bottle_imgs[idx % len(bottle_imgs)],
            )
            for idx, (adj, (note_en, note_ru), conc) in enumerate(selected_combos)
        ])

        gallery_objs = []
        for idx, perfume in enumerate(perfumes):
            gallery_objs.append(PerfumeGallery(
                perfume=perfume,
                image=gal_imgs[idx % len(gal_imgs)],
                caption=f'Флакон и коробка — {perfume.name}',
            ))
            gallery_objs.append(PerfumeGallery(
                perfume=perfume,
                image=bottle_imgs[(idx + 3) % len(bottle_imgs)],
                caption=f'Крупный план — {perfume.name}',
            ))
        PerfumeGallery.objects.bulk_create(gallery_objs)

        statuses = [Order.Status.created, Order.Status.paid, Order.Status.shipped, Order.Status.delivered, Order.Status.cancelled]
        orders_to_create = []
        orders_lines = []
        for i in range(1, 1001):
            c = demo_client if i <= 5 else choice(clients)
            m = demo_manager if i <= 15 else choice(managers)
            chosen_perfumes = sample(perfumes, randint(1, 3))
            lines = [(perf, randint(1, 2), perf.price) for perf in chosen_perfumes]
            total = sum(price * qty for _, qty, price in lines)
            st = Order.Status.created if i <= 3 else choice(statuses)
            orders_to_create.append(Order(
                client=c,
                manager=m,
                status=st,
                total_price=total,
                delivery_address=fake.address(),
                comment=choice(['', 'Позвонить за час', 'Подарочная упаковка']),
                tracking_number=f'ARM-{100000 + i}',
            ))
            orders_lines.append(lines)

        created_orders = Order.objects.bulk_create(orders_to_create)
        order_items = []
        for order, lines in zip(created_orders, orders_lines):
            for perf, qty, price in lines:
                order_items.append(OrderItem(
                    order=order,
                    perfume=perf,
                    quantity=qty,
                    price_at_purchase=price,
                ))
        OrderItem.objects.bulk_create(order_items)

        self.stdout.write(self.style.SUCCESS(
            f'OK: брендов={Brand.objects.count()}, '
            f'категорий={Category.objects.count()}, '
            f'парфюмов={Perfume.objects.count()}, '
            f'фото={PerfumeGallery.objects.count()}, '
            f'заказов={Order.objects.count()}, позиций={OrderItem.objects.count()}'
        ))
        self.stdout.write('Тестовые аккаунты:')
        self.stdout.write('  Клиент:    client1 / ClientPass123!')
        self.stdout.write('  Менеджеры: manager1, manager2, manager3 / ManagerPass123!')
        self.stdout.write('  Админ:     ваш суперюзер (createsuperuser)')
