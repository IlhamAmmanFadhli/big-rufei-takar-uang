
from django import forms
from .models import Product


# FORM TAMBAH PRODUK
class ProductForm(forms.ModelForm):

    class Meta:
        model = Product

        fields = [
            'code',
            'name',
            'purchase_price',
            'selling_price',
            'stock',
            'unit',
            'description',
            'is_active',
        ]

        labels = {
            'code': 'Kode Produk',
            'name': 'Nama Produk',
            'purchase_price': 'Harga Beli Awal',
            'selling_price': 'Harga Jual',
            'stock': 'Stok Awal',
            'unit': 'Satuan',
            'description': 'Deskripsi Produk',
            'is_active': 'Produk Aktif',
        }


# FORM EDIT PRODUK
class ProductUpdateForm(forms.ModelForm):

    class Meta:
        model = Product

        fields = [
            'code',
            'name',
            'selling_price',
            'unit',
            'description',
            'is_active',
        ]

        labels = {
            'code': 'Kode Produk',
            'name': 'Nama Produk',
            'selling_price': 'Harga Jual',
            'unit': 'Satuan',
            'description': 'Deskripsi Produk',
            'is_active': 'Produk Aktif',
        }


# ==========================================
# FORM PENYESUAIAN STOK
# ==========================================

class StockAdjustmentForm(forms.Form):

    product = forms.ModelChoiceField(
        queryset=Product.objects.filter(is_active=True),
        label='Pilih Produk',
        empty_label='-- Pilih Produk --'
    )

    adjustment_type = forms.ChoiceField(
        choices=[
            ('ADD', 'Tambah Stok'),
            ('REDUCE', 'Kurangi Stok'),
        ],
        label='Jenis Penyesuaian'
    )

    quantity = forms.IntegerField(
        min_value=1,
        label='Jumlah Penyesuaian'
    )

    notes = forms.CharField(
        label='Alasan Penyesuaian',
        widget=forms.Textarea(attrs={
            'rows': 3,
            'placeholder': 'Contoh: Barang rusak, stok fisik berbeda, atau koreksi stok.'
        })
    )


class ProductUpdateForm(forms.ModelForm):

    class Meta:
        model = Product

        fields = [
            'code',
            'name',
            'selling_price',
            'unit',
            'description',
            'is_active',
        ]

        labels = {
            'code': 'Kode Produk',
            'name': 'Nama Produk',
            'selling_price': 'Harga Jual',
            'unit': 'Satuan',
            'description': 'Deskripsi Produk',
            'is_active': 'Produk Aktif',
        }
