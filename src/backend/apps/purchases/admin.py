
from django.contrib import admin

from .models import Purchase, PurchaseItem


class PurchaseItemInline(admin.TabularInline):

    model = PurchaseItem

    extra = 0
    can_delete = False

    fields = [
        'product',
        'product_code',
        'product_name',
        'unit',
        'quantity',
        'unit_price',
        'subtotal',
        'allocated_shipping',
        'unit_cost',
    ]

    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):

    list_display = [
        'invoice_number',
        'supplier_name',
        'purchase_date',
        'subtotal',
        'shipping_cost',
        'total_amount',
        'created_by',
    ]

    search_fields = [
        'invoice_number',
        'supplier_name',
    ]

    list_filter = [
        'purchase_date',
    ]

    ordering = [
        '-purchase_date',
    ]

    fields = [
        'invoice_number',
        'supplier_name',
        'supplier_phone',
        'purchase_date',
        'subtotal',
        'shipping_cost',
        'total_amount',
        'created_by',
        'notes',
        'created_at',
    ]

    readonly_fields = fields

    inlines = [
        PurchaseItemInline,
    ]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PurchaseItem)
class PurchaseItemAdmin(admin.ModelAdmin):

    list_display = [
        'purchase',
        'product_name',
        'quantity',
        'unit_price',
        'allocated_shipping',
        'unit_cost',
        'subtotal',
    ]

    search_fields = [
        'product_name',
        'product_code',
        'purchase__invoice_number',
    ]

    readonly_fields = [
        'purchase',
        'product',
        'product_code',
        'product_name',
        'unit',
        'quantity',
        'unit_price',
        'subtotal',
        'allocated_shipping',
        'unit_cost',
    ]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
