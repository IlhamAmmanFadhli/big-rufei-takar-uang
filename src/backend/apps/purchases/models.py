
import uuid
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


def generate_purchase_invoice():
    local_time = timezone.localtime(timezone.now())

    return (
        f"PUR-{local_time:%Y%m%d%H%M%S}-"
        f"{uuid.uuid4().hex[:6].upper()}"
    )


class Purchase(models.Model):

    invoice_number = models.CharField(
        max_length=40,
        unique=True,
        default=generate_purchase_invoice,
        editable=False
    )

    supplier_name = models.CharField(
        max_length=150,
        verbose_name='Nama Supplier'
    )

    supplier_phone = models.CharField(
        max_length=30,
        blank=True,
        verbose_name='Nomor Telepon Supplier'
    )

    purchase_date = models.DateTimeField(
        default=timezone.now,
        verbose_name='Tanggal Pembelian'
    )

    subtotal = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal('0.00')
    )

    shipping_cost = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name='Ongkos Kirim'
    )

    total_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal('0.00')
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='purchases'
    )

    notes = models.TextField(
        blank=True,
        verbose_name='Catatan'
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ['-purchase_date']
        verbose_name = 'Pembelian'
        verbose_name_plural = 'Daftar Pembelian'

    def __str__(self):
        return self.invoice_number

    def recalculate_total(self):

        self.subtotal = (
            self.items.aggregate(
                total=models.Sum('subtotal')
            )['total']
            or Decimal('0.00')
        )

        self.total_amount = (
            self.subtotal + self.shipping_cost
        )

        self.save(
            update_fields=[
                'subtotal',
                'total_amount'
            ]
        )



class PurchaseItem(models.Model):

    purchase = models.ForeignKey(
        Purchase,
        on_delete=models.PROTECT,
        related_name='items'
    )

    product = models.ForeignKey(
        'products.Product',
        on_delete=models.PROTECT,
        related_name='purchase_items'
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
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name='Harga Beli Satuan'
    )

    subtotal = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal('0.00')
    )

    allocated_shipping = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='Alokasi Ongkir'
    )

    unit_cost = models.DecimalField(
        max_digits=14,
        decimal_places=6,
        default=Decimal('0.000000'),
        verbose_name='HPP Termasuk Ongkir'
    )

    def save(self, *args, **kwargs):

        if self.product_id:

            if not self.product_code:
                self.product_code = self.product.code

            if not self.product_name:
                self.product_name = self.product.name

            if not self.unit:
                self.unit = self.product.unit

        self.subtotal = (
            self.unit_price * self.quantity
        )

        self.unit_cost = (
            self.subtotal + self.allocated_shipping
        ) / self.quantity

        super().save(*args, **kwargs)

    class Meta:
        verbose_name = 'Detail Pembelian'
        verbose_name_plural = 'Detail Pembelian'

    def __str__(self):
        return f'{self.product_name} x {self.quantity}'

