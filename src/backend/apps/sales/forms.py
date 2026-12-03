
from decimal import Decimal

from django import forms
from django.forms import formset_factory

from apps.products.models import Product
from .models import Sale


class SaleItemForm(forms.Form):

    product = forms.ModelChoiceField(
        queryset=Product.objects.filter(
            is_active=True
        ).order_by('name'),
        empty_label='-- Pilih Produk --',
        label='Produk'
    )

    quantity = forms.IntegerField(
        min_value=1,
        label='Jumlah'
    )


class SalePaymentForm(forms.Form):

    payment_method = forms.ChoiceField(
        choices=Sale.PaymentMethod.choices,
        initial=Sale.PaymentMethod.CASH,
        label='Metode Pembayaran'
    )

    amount_paid = forms.DecimalField(
        max_digits=14,
        decimal_places=2,
        min_value=Decimal('0.00'),
        label='Uang Dibayarkan'
    )


SaleItemFormSet = formset_factory(
    SaleItemForm,
    extra=1,
    can_delete=False
)
