from django.contrib.auth.models import User
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class Profile(models.Model):
    class Role(models.IntegerChoices):
        undefined = 0, 'Неопределённый'
        client = 1, 'Клиент'
        manager = 2, 'Менеджер'

    user = models.OneToOneField('auth.User', on_delete=models.CASCADE, null=True, blank=True, related_name='profile')
    role = models.IntegerField('Роль', choices=Role.choices, default=Role.client)
    name = models.CharField('Имя', max_length=150, blank=True, default='')
    phone = models.CharField('Телефон', max_length=20, blank=True, default='')
    totp_key = models.CharField('Ключ TOTP', max_length=64, blank=True, default='')

    class Meta:
        verbose_name = 'Профиль'
        verbose_name_plural = 'Профили'

    def __str__(self):
        return self.user.username if self.user else f'Profile {self.id}'


@receiver(post_save, sender=User)
def on_user_create(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance, role=Profile.Role.client)


class Brand(models.Model):
    name = models.TextField('Название')
    country = models.TextField('Страна', blank=True, default='')
    logo = models.ImageField('Логотип', upload_to='brands/', null=True, blank=True)

    class Meta:
        verbose_name = 'Бренд'
        verbose_name_plural = 'Бренды'

    def __str__(self):
        return self.name


class Category(models.Model):
    name = models.TextField('Название')
    description = models.TextField('Описание', blank=True, default='')
    picture = models.ImageField('Изображение', upload_to='categories/', null=True, blank=True)

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'

    def __str__(self):
        return self.name


class Perfume(models.Model):
    brand = models.ForeignKey('Brand', on_delete=models.CASCADE, related_name='perfumes', verbose_name='Бренд')
    category = models.ForeignKey('Category', on_delete=models.SET_NULL, null=True, blank=True, related_name='perfumes', verbose_name='Категория')
    name = models.TextField('Название')
    description = models.TextField('Описание', blank=True, default='')
    volume_ml = models.IntegerField('Объём, мл', default=50)
    price = models.DecimalField('Цена', max_digits=10, decimal_places=2, default=0)
    stock_quantity = models.IntegerField('Остаток на складе', default=0)
    bottle_image = models.ImageField('Изображение флакона', upload_to='perfumes/', null=True, blank=True)

    class Meta:
        verbose_name = 'Парфюм'
        verbose_name_plural = 'Парфюмы'

    def __str__(self):
        return self.name


class PerfumeGallery(models.Model):
    perfume = models.ForeignKey('Perfume', on_delete=models.CASCADE, related_name='gallery', verbose_name='Парфюм')
    image = models.ImageField('Изображение', upload_to='perfume_gallery/')
    caption = models.TextField('Подпись', blank=True, default='')

    class Meta:
        verbose_name = 'Фото галереи'
        verbose_name_plural = 'Галерея парфюма'

    def __str__(self):
        return f'{self.perfume.name} #{self.id}'


class Order(models.Model):
    class Status(models.TextChoices):
        created = 'created', 'Создан'
        paid = 'paid', 'Оплачен'
        shipped = 'shipped', 'Отправлен'
        delivered = 'delivered', 'Доставлен'
        cancelled = 'cancelled', 'Отменён'

    client = models.ForeignKey('auth.User', on_delete=models.CASCADE, null=True, blank=True, related_name='orders', verbose_name='Клиент')
    manager = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='managed_orders', verbose_name='Менеджер')
    status = models.CharField('Статус', max_length=20, choices=Status.choices, default=Status.created)
    total_price = models.DecimalField('Итоговая сумма', max_digits=10, decimal_places=2, default=0)
    delivery_address = models.TextField('Адрес доставки', blank=True, default='')
    comment = models.TextField('Комментарий', blank=True, default='')
    tracking_number = models.TextField('Трек-номер', blank=True, default='')

    class Meta:
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'

    def __str__(self):
        return f'Заказ #{self.id}'


class OrderItem(models.Model):
    order = models.ForeignKey('Order', on_delete=models.CASCADE, related_name='items', verbose_name='Заказ')
    perfume = models.ForeignKey('Perfume', on_delete=models.CASCADE, related_name='order_items', verbose_name='Парфюм')
    quantity = models.IntegerField('Количество', default=1)
    price_at_purchase = models.DecimalField('Цена при покупке', max_digits=10, decimal_places=2, default=0)

    class Meta:
        verbose_name = 'Позиция заказа'
        verbose_name_plural = 'Позиции заказа'

    def __str__(self):
        return f'{self.perfume.name} x {self.quantity}'
