
from django.conf import settings
from django.db import models


class Product(models.Model):
    code = models.CharField(
        max_length=30,
        unique=True,
        verbose_name='Kode Produk'
    )

    name = models.CharField(
        max_length=150,
        verbose_name='Nama Produk'
    )

    purchase_price = models.DecimalField(
        max_digits=18,
        decimal_places=6,
        default=0,
        verbose_name='Harga Beli'
    )

    selling_price = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        verbose_name='Harga Jual'
    )

    stock = models.PositiveIntegerField(
        default=0,
        verbose_name='Stok'
    )

    unit = models.CharField(
        max_length=30,
        default='pcs',
        verbose_name='Satuan'
    )

    description = models.TextField(
        blank=True,
        verbose_name='Deskripsi'
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Produk'
        verbose_name_plural = 'Daftar Produk'

    def __str__(self):
        return f'{self.code} - {self.name}'


# ==========================================
# RIWAYAT PERUBAHAN STOK
# ==========================================

class StockMovement(models.Model):

    MOVEMENT_CHOICES = [
        ('OPENING', 'Stok Awal'),
        ('PURCHASE', 'Pembelian'),
        ('SALE', 'Penjualan'),
        ('ADJUSTMENT', 'Penyesuaian Stok'),
    ]

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name='stock_movements',
        verbose_name='Produk'
    )

    movement_type = models.CharField(
        max_length=20,
        choices=MOVEMENT_CHOICES,
        verbose_name='Jenis Perubahan'
    )

    quantity_change = models.IntegerField(
        verbose_name='Perubahan Stok'
    )

    stock_before = models.PositiveIntegerField(
        verbose_name='Stok Sebelum'
    )

    stock_after = models.PositiveIntegerField(
        verbose_name='Stok Sesudah'
    )

    reference_number = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='Nomor Referensi'
    )

    notes = models.TextField(
        blank=True,
        verbose_name='Keterangan'
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='stock_movements',
        verbose_name='Dicatat Oleh'
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Riwayat Perubahan Stok'
        verbose_name_plural = 'Riwayat Perubahan Stok'

    def __str__(self):
        return (
            f'{self.product.name} - '
            f'{self.get_movement_type_display()}'
        )
