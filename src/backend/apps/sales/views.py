
from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import (
    Count,
    DecimalField,
    ExpressionWrapper,
    F,
    Sum,
)
from django.db.models.functions import TruncDate, TruncMonth
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

from apps.products.models import Product, StockMovement
from apps.purchases.models import Purchase, PurchaseItem

from .models import Sale, SaleItem
from .forms import SaleItemFormSet, SalePaymentForm


@login_required
def sale_create_view(request):

    if request.method == 'POST':

        item_formset = SaleItemFormSet(
            request.POST,
            prefix='items'
        )

        payment_form = SalePaymentForm(request.POST)

        if item_formset.is_valid() and payment_form.is_valid():

            selected_items = []

            for form in item_formset:
                data = getattr(form, 'cleaned_data', {})

                product = data.get('product')
                quantity = data.get('quantity')

                if product and quantity:
                    selected_items.append({
                        'product': product,
                        'quantity': quantity
                    })

            if not selected_items:
                messages.error(
                    request,
                    'Pilih minimal satu produk.'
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
                        'Gabungkan jumlahnya dalam satu baris.'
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
                                continue

                            if product.stock < item['quantity']:
                                errors.append(
                                    f'Stok {product.name} tidak mencukupi. '
                                    f'Sisa stok: {product.stock}.'
                                )

                        if errors:

                            for error in errors:
                                messages.error(request, error)

                        else:

                            total = sum(
                                (
                                    products_by_id[item['product'].pk].selling_price
                                    * item['quantity']
                                    for item in selected_items
                                ),
                                Decimal('0.00')
                            )

                            amount_paid = payment_form.cleaned_data[
                                'amount_paid'
                            ]

                            if amount_paid < total:

                                messages.error(
                                    request,
                                    'Uang pembayaran kurang dari total belanja.'
                                )

                            else:

                                sale = Sale.objects.create(
                                    cashier=request.user,
                                    payment_method=payment_form.cleaned_data[
                                        'payment_method'
                                    ],
                                    total_amount=total,
                                    amount_paid=amount_paid,
                                    change_amount=amount_paid - total
                                )

                                for item in selected_items:

                                    product = products_by_id[
                                        item['product'].pk
                                    ]

                                    SaleItem.objects.create(
                                        sale=sale,
                                        product=product,
                                        product_code=product.code,
                                        product_name=product.name,
                                        unit=product.unit,
                                        quantity=item['quantity'],
                                        unit_price=product.selling_price,
                                        unit_cost=product.purchase_price
                                    )

                                    # SIMPAN STOK SEBELUM PENJUALAN
                                    old_stock = product.stock

                                    # HITUNG STOK SETELAH PENJUALAN
                                    new_stock = old_stock - item['quantity']

                                    # PERBARUI STOK PRODUK
                                    product.stock = new_stock

                                    product.save(
                                        update_fields=[
                                            'stock',
                                            'updated_at'
                                        ]
                                    )

                                    # CATAT RIWAYAT PERUBAHAN STOK
                                    StockMovement.objects.create(
                                        product=product,
                                        movement_type='SALE',
                                        quantity_change=-item['quantity'],
                                        stock_before=old_stock,
                                        stock_after=new_stock,
                                        reference_number=sale.invoice_number,
                                        notes=f'Penjualan barang: {sale.invoice_number}',
                                        created_by=request.user
                                    )

                                messages.success(
                                    request,
                                    f'Transaksi {sale.invoice_number} '
                                    'berhasil disimpan.'
                                )

                                return redirect('sale_create')

    else:

        item_formset = SaleItemFormSet(
            prefix='items'
        )

        payment_form = SalePaymentForm()

    products_data = list(
        Product.objects.filter(
            is_active=True
        ).values(
            'id',
            'name',
            'selling_price',
            'stock',
            'unit'
        )
    )

    return render(
        request,
        'sales/sale_form.html',
        {
            'item_formset': item_formset,
            'payment_form': payment_form,
            'products_data': products_data
        }
    )

@login_required
def sale_history_view(request):

    if getattr(request.user, 'role', None) == 'owner':
        sales = Sale.objects.all()
    else:
        sales = Sale.objects.filter(
            cashier=request.user
        )

    sales = sales.select_related(
        'cashier'
    ).order_by('-created_at')

    return render(
        request,
        'sales/sale_history.html',
        {
            'sales': sales
        }
    )


@login_required
def sale_detail_view(request, pk):

    if getattr(request.user, 'role', None) == 'owner':
        sales = Sale.objects.all()
    else:
        sales = Sale.objects.filter(
            cashier=request.user
        )

    sale = get_object_or_404(
        sales.select_related(
            'cashier'
        ).prefetch_related(
            'items'
        ),
        pk=pk
    )

    return render(
        request,
        'sales/sale_detail.html',
        {
            'sale': sale
        }
    )


# ==========================================
# LAPORAN PENJUALAN DAN KEUNTUNGAN
# KHUSUS OWNER
# ==========================================

@login_required
def sales_report_view(request):

    if getattr(request.user, 'role', None) != 'owner':
        messages.error(
            request,
            'Anda tidak memiliki akses ke laporan keuangan.'
        )
        return redirect('dashboard')

    today = timezone.localdate()

    default_start = today.replace(day=1)

    try:
        start_date = date.fromisoformat(
            request.GET.get(
                'start_date',
                default_start.isoformat()
            )
        )

        end_date = date.fromisoformat(
            request.GET.get(
                'end_date',
                today.isoformat()
            )
        )

    except (ValueError, TypeError):

        messages.error(
            request,
            'Format tanggal tidak valid.'
        )

        start_date = default_start
        end_date = today

    if start_date > end_date:

        messages.error(
            request,
            'Tanggal awal tidak boleh melebihi tanggal akhir.'
        )

        start_date = default_start
        end_date = today

    sales = Sale.objects.filter(
        created_at__date__gte=start_date,
        created_at__date__lte=end_date
    ).select_related(
        'cashier'
    ).order_by('-created_at')

    items = SaleItem.objects.filter(
        sale__in=sales
    )

    cost_expression = ExpressionWrapper(
        F('unit_cost') * F('quantity'),
        output_field=DecimalField(
            max_digits=24,
            decimal_places=6
        )
    )

    total_revenue = (
        sales.aggregate(
            total=Sum('total_amount')
        )['total']
        or Decimal('0.00')
    )

    total_cost = (
        items.aggregate(
            total=Sum(cost_expression)
        )['total']
        or Decimal('0.00')
    )

    total_profit = total_revenue - total_cost

    transaction_count = sales.count()

    total_quantity = (
        items.aggregate(
            total=Sum('quantity')
        )['total']
        or 0
    )

    # REKAP HARIAN

    daily_rows = list(
        sales.annotate(
            day=TruncDate('created_at')
        ).values(
            'day'
        ).annotate(
            omzet=Sum('total_amount'),
            jumlah_transaksi=Count('id')
        ).order_by('-day')
    )

    daily_costs = items.annotate(
        day=TruncDate('sale__created_at')
    ).values(
        'day'
    ).annotate(
        modal=Sum(cost_expression)
    )

    daily_cost_map = {
        row['day']: row['modal']
        for row in daily_costs
    }

    for row in daily_rows:

        row['modal'] = daily_cost_map.get(
            row['day'],
            Decimal('0.00')
        )

        row['laba'] = row['omzet'] - row['modal']

    # REKAP BULANAN

    monthly_rows = list(
        sales.annotate(
            month=TruncMonth('created_at')
        ).values(
            'month'
        ).annotate(
            omzet=Sum('total_amount'),
            jumlah_transaksi=Count('id')
        ).order_by('-month')
    )

    monthly_costs = items.annotate(
        month=TruncMonth('sale__created_at')
    ).values(
        'month'
    ).annotate(
        modal=Sum(cost_expression)
    )

    monthly_cost_map = {
        row['month']: row['modal']
        for row in monthly_costs
    }

    for row in monthly_rows:

        row['modal'] = monthly_cost_map.get(
            row['month'],
            Decimal('0.00')
        )

        row['laba'] = row['omzet'] - row['modal']

    return render(
        request,
        'sales/sales_report.html',
        {
            'start_date': start_date,
            'end_date': end_date,

            'total_revenue': total_revenue,
            'total_cost': total_cost,
            'total_profit': total_profit,

            'transaction_count': transaction_count,
            'total_quantity': total_quantity,

            'daily_rows': daily_rows,
            'monthly_rows': monthly_rows,

            'recent_sales': sales[:50]
        }
    )


# ==========================================
# LAPORAN KEUANGAN
# KHUSUS OWNER
# ==========================================

@login_required
def financial_report_view(request):
    """
    Menampilkan ringkasan keuangan usaha untuk Owner.

    Data yang ditampilkan:
    - Omzet penjualan
    - HPP barang terjual
    - Laba kotor
    - Total pembelian barang
    - Jumlah transaksi penjualan dan pembelian
    - Jumlah serta nilai persediaan saat ini
    - Rekap penjualan dan pembelian harian
    """

    if getattr(request.user, 'role', None) != 'owner':
        messages.error(
            request,
            'Anda tidak memiliki akses ke laporan keuangan.'
        )
        return redirect('dashboard')

    today = timezone.localdate()
    default_start = today.replace(day=1)

    # FILTER PERIODE LAPORAN

    try:
        start_date = date.fromisoformat(
            request.GET.get(
                'start_date',
                default_start.isoformat()
            )
        )

        end_date = date.fromisoformat(
            request.GET.get(
                'end_date',
                today.isoformat()
            )
        )

    except (ValueError, TypeError):
        messages.error(
            request,
            'Format tanggal tidak valid.'
        )
        start_date = default_start
        end_date = today

    if start_date > end_date:
        messages.error(
            request,
            'Tanggal awal tidak boleh melebihi tanggal akhir.'
        )
        start_date = default_start
        end_date = today

    # DATA PENJUALAN

    sales = Sale.objects.filter(
        created_at__date__gte=start_date,
        created_at__date__lte=end_date
    ).select_related(
        'cashier'
    ).order_by('-created_at')

    sale_items = SaleItem.objects.filter(
        sale__in=sales
    )

    # OMZET PENJUALAN

    total_revenue = (
        sales.aggregate(
            total=Sum('total_amount')
        )['total']
        or Decimal('0.00')
    )

    # HPP BARANG TERJUAL

    cost_expression = ExpressionWrapper(
        F('unit_cost') * F('quantity'),
        output_field=DecimalField(
            max_digits=24,
            decimal_places=6
        )
    )

    total_hpp = (
        sale_items.aggregate(
            total=Sum(cost_expression)
        )['total']
        or Decimal('0.00')
    )

    # total_cost disediakan sebagai nama alternatif agar tetap kompatibel
    # dengan template yang menggunakan nama variabel tersebut.
    total_cost = total_hpp

    # LABA KOTOR

    gross_profit = total_revenue - total_hpp

    # DATA PEMBELIAN
    # Gunakan purchase_date sebagai tanggal transaksi pembelian,
    # bukan created_at (waktu data dicatat ke database).

    purchases = Purchase.objects.filter(
        purchase_date__date__gte=start_date,
        purchase_date__date__lte=end_date
    ).order_by('-purchase_date')

    purchase_items = PurchaseItem.objects.filter(
        purchase__in=purchases
    )

    total_purchase = (
        purchases.aggregate(
            total=Sum('total_amount')
        )['total']
        or Decimal('0.00')
    )

    total_purchased_quantity = (
        purchase_items.aggregate(
            total=Sum('quantity')
        )['total']
        or 0
    )

    # JUMLAH TRANSAKSI

    sales_count = sales.count()
    transaction_count = sales_count
    purchase_count = purchases.count()

    # NILAI DAN JUMLAH PERSEDIAAN SAAT INI

    inventory_expression = ExpressionWrapper(
        F('stock') * F('purchase_price'),
        output_field=DecimalField(
            max_digits=24,
            decimal_places=6
        )
    )

    inventory_value = (
        Product.objects.aggregate(
            total=Sum(inventory_expression)
        )['total']
        or Decimal('0.00')
    )

    inventory_quantity = (
        Product.objects.aggregate(
            total=Sum('stock')
        )['total']
        or 0
    )

    # REKAP PENJUALAN HARIAN

    daily_sales = list(
        sales.annotate(
            day=TruncDate('created_at')
        ).values(
            'day'
        ).annotate(
            omzet=Sum('total_amount'),
            jumlah_transaksi=Count('id')
        ).order_by('-day')
    )

    daily_sale_costs = sale_items.annotate(
        day=TruncDate('sale__created_at')
    ).values(
        'day'
    ).annotate(
        hpp=Sum(cost_expression)
    )

    daily_sale_cost_map = {
        row['day']: row['hpp']
        for row in daily_sale_costs
    }

    for row in daily_sales:
        row['hpp'] = daily_sale_cost_map.get(
            row['day'],
            Decimal('0.00')
        )
        row['laba_kotor'] = row['omzet'] - row['hpp']

    # REKAP PEMBELIAN HARIAN

    daily_purchases = list(
        purchases.annotate(
            day=TruncDate('purchase_date')
        ).values(
            'day'
        ).annotate(
            total=Sum('total_amount'),
            jumlah_transaksi=Count('id')
        ).order_by('-day')
    )

    # DATA TERBARU UNTUK TABEL RINGKASAN

    recent_sales = sales[:10]
    recent_purchases = purchases[:10]

    # KIRIM SEMUA VARIABEL YANG DIPAKAI TEMPLATE.
    # Beberapa nama disediakan sebagai alias untuk kompatibilitas.

    context = {
        'start_date': start_date,
        'end_date': end_date,

        'total_revenue': total_revenue,
        'total_hpp': total_hpp,
        'total_cost': total_cost,
        'gross_profit': gross_profit,

        'total_purchase': total_purchase,
        'purchase_count': purchase_count,

        'sales_count': sales_count,
        'transaction_count': transaction_count,

        'inventory_value': inventory_value,
        'inventory_quantity': inventory_quantity,
        'total_purchased_quantity': total_purchased_quantity,

        'daily_sales': daily_sales,
        'daily_purchases': daily_purchases,

        'recent_sales': recent_sales,
        'recent_purchases': recent_purchases,
    }

    return render(
        request,
        'sales/financial_report.html',
        context
    )
