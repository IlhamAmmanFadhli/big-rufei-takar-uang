
from django.contrib import admin

from .models import Product, StockMovement


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):

    list_display = (
        'code',
        'name',
        'purchase_price',
        'selling_price',
        'stock',
        'unit',
        'is_active',
    )

    search_fields = (
        'code',
        'name',
    )

    list_filter = (
        'is_active',
        'unit',
    )

    ordering = ('name',)

    list_per_page = 25

    # Harga modal dan stok tidak boleh diedit langsung.
    readonly_fields = (
        'purchase_price',
        'stock',
        'created_at',
        'updated_at',
    )

    # Produk tidak boleh dihapus sembarangan.
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):

    list_display = (
        'created_at',
        'product',
        'movement_type',
        'quantity_change',
        'stock_before',
        'stock_after',
        'reference_number',
        'created_by',
    )

    search_fields = (
        'product__code',
        'product__name',
        'reference_number',
        'created_by__username',
    )

    list_filter = (
        'movement_type',
        'created_at',
    )

    ordering = ('-created_at',)

    date_hierarchy = 'created_at'

    list_per_page = 50

    # Semua informasi riwayat hanya boleh dibaca.
    readonly_fields = (
        'product',
        'movement_type',
        'quantity_change',
        'stock_before',
        'stock_after',
        'reference_number',
        'notes',
        'created_by',
        'created_at',
    )

    # Riwayat tidak boleh ditambahkan secara manual.
    def has_add_permission(self, request):
        return False

    # Riwayat tidak boleh diedit.
    def has_change_permission(self, request, obj=None):
        return False

    # Riwayat tidak boleh dihapus.
    def has_delete_permission(self, request, obj=None):
        return False
