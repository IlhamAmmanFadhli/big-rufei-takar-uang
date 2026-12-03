
from decimal import Decimal

from django import forms
from django.forms import formset_factory

from apps.products.models import Product


class PurchaseForm(forms.Form):

    supplier_name = forms.CharField(
        max_length=150,
        label='Nama Supplier'
    )

    supplier_phone = forms.CharField(
        max_length=30,
        required=False,
        label='Nomor Telepon Supplier'
    )

    shipping_cost = forms.DecimalField(
        max_digits=14,
        decimal_places=2,
        min_value=Decimal('0.01'),
        initial=Decimal('0.00'),
        label='Ongkos Kirim'
    )

    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 3
        }),
        label='Catatan'
    )


class PurchaseItemForm(forms.Form):

    product = forms.ModelChoiceField(
        queryset=Product.objects.filter(
            is_active=True
        ).order_by('name'),
        empty_label='-- Pilih Produk --',
        label='Produk'
    )

    quantity = forms.IntegerField(
        min_value=1,
        label='Jumlah Pembelian'
    )

    unit_price = forms.DecimalField(
        max_digits=14,
        decimal_places=2,
        min_value=Decimal('0.01'),
        label='Harga Beli Satuan'
    )


PurchaseItemFormSet = formset_factory(
    PurchaseItemForm,
    extra=1,
    can_delete=False
)
