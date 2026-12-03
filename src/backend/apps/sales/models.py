
import uuid
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


def generate_invoice_number():
    local_time = timezone.localtime(timezone.now())

    return (
        f"TRX-{local_time:%Y%m%d%H%M%S}-"
        f"{uuid.uuid4().hex[:6].upper()}"
    )

class Sale(models.Model):

    class PaymentMethod(models.TextChoices):
        CASH = 'cash', 'Tunai'
        TRANSFER = 'transfer', 'Transfer'
        QRIS = 'qris', 'QRIS'

    invoice_number = models.CharField(
        max_length=40,
        unique=True,
        default=generate_invoice_number,
        editable=False
    )

    cashier = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='sales'
    )

    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.CASH
    )

    total_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0
    )

    amount_paid = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0
    )

    change_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Transaksi Penjualan'
        verbose_name_plural = 'Daftar Transaksi Penjualan'

    def __str__(self):
        return self.invoice_number

    def recalculate_total(self):
        total = (
            self.items.aggregate(
                total=models.Sum('subtotal')
            )['total']
            or Decimal('0.00')
        )

        self.total_amount = total
        self.change_amount = max(
            self.amount_paid - total,
            Decimal('0.00')
        )

        self.save(
            update_fields=['total_amount', 'change_amount']
        )


class SaleItem(models.Model):

    sale = models.ForeignKey(
        Sale,
        on_delete=models.CASCADE,
        related_name='items'
    )

    product = models.ForeignKey(
        'products.Product',
        on_delete=models.PROTECT,
        related_name='sale_items'
    )

    product_code = models.CharField(
        max_length=30
    )

    product_name = models.CharField(
        max_length=150
    )

    unit = models.CharField(
        max_length=30
    )

    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    unit_price = models.DecimalField(
        max_digits=14,
        decimal_places=2
    )

    unit_cost = models.DecimalField(
    max_digits=14,
    decimal_places=6,
    default=Decimal('0.000000'),
    verbose_name='Harga Beli Saat Transaksi'
)

    subtotal = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0
    )

    def save(self, *args, **kwargs):

        if self.product_id:
            if not self.product_code:
                self.product_code = self.product.code

            if not self.product_name:
                self.product_name = self.product.name

            if not self.unit:
                self.unit = self.product.unit

        self.subtotal = self.unit_price * self.quantity

        super().save(*args, **kwargs)

    class Meta:
        verbose_name = 'Detail Penjualan'
        verbose_name_plural = 'Detail Penjualan'

    def __str__(self):
        return f'{self.product_name} x {self.quantity}'
