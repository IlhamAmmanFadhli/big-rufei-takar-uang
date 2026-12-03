
from decimal import Decimal, ROUND_HALF_UP, ROUND_DOWN

from django.contrib import messages
from django.db import transaction
from django.shortcuts import render, redirect

from apps.accounts.views import owner_required
from apps.products.models import Product, StockMovement

from .models import Purchase, PurchaseItem
from .forms import PurchaseForm, PurchaseItemFormSet


@owner_required
def purchase_create_view(request):

    if request.method == 'POST':

        purchase_form = PurchaseForm(request.POST)

        item_formset = PurchaseItemFormSet(
            request.POST,
            prefix='items'
        )

        if purchase_form.is_valid() and item_formset.is_valid():

            selected_items = []

            for form in item_formset:

                data = form.cleaned_data

                product = data.get('product')
                quantity = data.get('quantity')
                unit_price = data.get('unit_price')

                if product and quantity and unit_price is not None:

                    selected_items.append({
                        'product': product,
                        'quantity': quantity,
                        'unit_price': unit_price
                    })

            if not selected_items:

                messages.error(
                    request,
                    'Pilih minimal satu produk pembelian.'
                )

            else:

                product_ids = [
                    item['product'].pk
                    for item in selected_items
                ]

                if len(product_ids) != len(set(product_ids)):

                    messages.error(
                        request,
                        'Produk yang sama tidak boleh dipilih dua kali. '
                        'Gabungkan jumlah pembelian dalam satu baris.'
                    )

                else:

                    with transaction.atomic():

                        locked_products = Product.objects.select_for_update().filter(
                            pk__in=product_ids
                        ).order_by('pk')

                        products_by_id = {
                            product.pk: product
                            for product in locked_products
                        }

                        errors = []

                        for item in selected_items:

                            product = products_by_id.get(
                                item['product'].pk
                            )

                            if product is None or not product.is_active:

                                errors.append(
                                    'Produk tidak ditemukan atau tidak aktif.'
                                )

                        subtotal = sum(
                            (
                                item['unit_price'] * item['quantity']
                                for item in selected_items
                            ),
                            Decimal('0.00')
                        )

                        shipping_cost = purchase_form.cleaned_data[
                            'shipping_cost'
                        ]

                        if subtotal <= Decimal('0.00'):

                            errors.append(
                                'Total harga barang harus lebih dari Rp0.'
                            )

                        if errors:

                            for error in errors:
                                messages.error(request, error)

                        else:

                            purchase = Purchase.objects.create(
                                supplier_name=purchase_form.cleaned_data[
                                    'supplier_name'
                                ],
                                supplier_phone=purchase_form.cleaned_data[
                                    'supplier_phone'
                                ],
                                shipping_cost=shipping_cost,
                                subtotal=subtotal,
                                total_amount=subtotal + shipping_cost,
                                created_by=request.user,
                                notes=purchase_form.cleaned_data['notes']
                            )
      
                            total_quantity = sum(
                                item['quantity']
                                for item in selected_items
                            )

                            allocated_total = Decimal('0.00')

                            for index, item in enumerate(selected_items):

                                product = products_by_id[item['product'].pk]

                                quantity = item['quantity']
                                unit_price = item['unit_price']

                                line_subtotal = unit_price * quantity

                                # Alokasi ongkir berdasarkan jumlah unit.
                                if index == len(selected_items) - 1:

                                    allocated_shipping = (
                                        shipping_cost - allocated_total
                                    )

                                else:

                                    allocated_shipping = (
                                        shipping_cost
                                        * Decimal(quantity)
                                        / Decimal(total_quantity)
                                    ).quantize(
                                        Decimal('0.01'),
                                        rounding=ROUND_DOWN
                                    )

                                    allocated_total += allocated_shipping

                                incoming_total_cost = (
                                    line_subtotal + allocated_shipping
                                )

                                # Simpan detail pembelian.
                                PurchaseItem.objects.create(
                                    purchase=purchase,
                                    product=product,
                                    product_code=product.code,
                                    product_name=product.name,
                                    unit=product.unit,
                                    quantity=quantity,
                                    unit_price=unit_price,
                                    allocated_shipping=allocated_shipping
                                )

                                # Hitung Moving Average.
                                old_stock = product.stock
                                old_cost = product.purchase_price

                                new_stock = old_stock + quantity

                                total_inventory_cost = (
                                    Decimal(old_stock) * old_cost
                                    + incoming_total_cost
                                )

                                new_average_cost = (
                                    total_inventory_cost
                                    / Decimal(new_stock)
                                ).quantize(
                                    Decimal('0.000001'),
                                    rounding=ROUND_HALF_UP
                                )

                                # Perbarui stok dan harga modal.
                                product.stock = new_stock
                                product.purchase_price = new_average_cost

                                product.save(
                                    update_fields=[
                                        'stock',
                                        'purchase_price',
                                        'updated_at'
                                    ]
                                )

                                # CATAT RIWAYAT PERUBAHAN STOK
                                StockMovement.objects.create(
                                    product=product,
                                    movement_type='PURCHASE',
                                    quantity_change=quantity,
                                    stock_before=old_stock,
                                    stock_after=new_stock,
                                    reference_number=purchase.invoice_number,
                                    notes=f'Pembelian barang: {purchase.invoice_number}',
                                    created_by=request.user
                                    )

                            messages.success(
                                request,
                                f'Pembelian {purchase.invoice_number} '
                                'berhasil disimpan. '
                                'Stok dan modal produk berhasil diperbarui.'
                            )

                            return redirect('purchase_create')

    else:

        purchase_form = PurchaseForm()

        item_formset = PurchaseItemFormSet(
            prefix='items'
        )

    return render(
        request,
        'purchases/purchase_form.html',
        {
            'purchase_form': purchase_form,
            'item_formset': item_formset
        }
    )
