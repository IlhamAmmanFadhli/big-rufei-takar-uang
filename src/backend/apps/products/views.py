
from django.contrib import messages
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404

from apps.accounts.views import owner_required
from .models import Product, StockMovement
from .forms import ProductForm, ProductUpdateForm, StockAdjustmentForm


# Menampilkan daftar produk
@owner_required
def product_list_view(request):
    products = Product.objects.all()

    return render(
        request,
        'products/product_list.html',
        {'products': products}
    )


# Menambahkan produk
@owner_required
def product_create_view(request):

    if request.method == 'POST':

        form = ProductForm(request.POST)

        if form.is_valid():

            with transaction.atomic():

                product = form.save()

                # Catat stok awal jika produk memiliki stok.
                if product.stock > 0:

                    StockMovement.objects.create(
                        product=product,
                        movement_type='OPENING',
                        quantity_change=product.stock,
                        stock_before=0,
                        stock_after=product.stock,
                        reference_number=f'OPENING-{product.code}',
                        notes='Stok awal saat produk dibuat.',
                        created_by=request.user
                    )

            messages.success(
                request,
                f'Produk {product.name} berhasil ditambahkan. '
                'Stok awal berhasil dicatat.'
            )

            return redirect('product_list')

    else:

        form = ProductForm()

    return render(
        request,
        'products/product_form.html',
        {
            'form': form,
            'judul': 'Tambah Produk',
            'tombol': 'Simpan Produk'
        }
    )

# Mengedit produk
@owner_required

@owner_required
def product_update_view(request, pk):

    product = get_object_or_404(Product, pk=pk)

    if request.method == 'POST':

        form = ProductUpdateForm(
            request.POST,
            instance=product
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                f'Produk {product.name} berhasil diperbarui.'
            )

            return redirect('product_list')

    else:

        form = ProductUpdateForm(
            instance=product
        )

    return render(
        request,
        'products/product_form.html',
        {
            'form': form,
            'judul': f'Edit Produk: {product.name}',
            'tombol': 'Simpan Perubahan'
        }
    )

# Menghapus produk
@owner_required
def product_delete_view(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if request.method == 'POST':
        nama_produk = product.name
        product.delete()

        messages.success(
            request,
            f'Produk {nama_produk} berhasil dihapus.'
        )

        return redirect('product_list')

    return render(
        request,
        'products/product_confirm_delete.html',
        {'product': product}
    )


@owner_required
def stock_adjustment_view(request):

    if request.method == 'POST':

        form = StockAdjustmentForm(request.POST)

        if form.is_valid():

            product_id = form.cleaned_data['product'].pk
            adjustment_type = form.cleaned_data['adjustment_type']
            quantity = form.cleaned_data['quantity']
            notes = form.cleaned_data['notes']

            with transaction.atomic():

                product = Product.objects.select_for_update().filter(
                    pk=product_id,
                    is_active=True
                ).first()

                if product is None:

                    form.add_error(
                        'product',
                        'Produk tidak ditemukan atau tidak aktif.'
                    )

                else:

                    stock_before = product.stock

                    if adjustment_type == 'REDUCE' and quantity > stock_before:

                        form.add_error(
                            'quantity',
                            f'Stok tidak mencukupi. Stok tersedia: {stock_before}.'
                        )

                    else:

                        if adjustment_type == 'ADD':
                            quantity_change = quantity
                        else:
                            quantity_change = -quantity

                        stock_after = stock_before + quantity_change

                        product.stock = stock_after

                        product.save(
                            update_fields=[
                                'stock',
                                'updated_at'
                            ]
                        )

                        StockMovement.objects.create(
                            product=product,
                            movement_type='ADJUSTMENT',
                            quantity_change=quantity_change,
                            stock_before=stock_before,
                            stock_after=stock_after,
                            reference_number='',
                            notes=notes,
                            created_by=request.user
                        )

                        messages.success(
                            request,
                            f'Penyesuaian stok {product.name} berhasil. '
                            f'Stok sekarang: {stock_after}.'
                        )

                        return redirect('stock_history')

    else:

        form = StockAdjustmentForm()

    return render(
        request,
        'products/stock_adjustment.html',
        {
            'form': form
        }
    )


@owner_required
def stock_history_view(request):

    movements = StockMovement.objects.select_related(
        'product',
        'created_by'
    ).order_by('-created_at')

    return render(
        request,
        'products/stock_history.html',
        {
            'movements': movements
        }
    )
