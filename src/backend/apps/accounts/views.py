from functools import wraps

from django.core.exceptions import PermissionDenied
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash

from .models import User
from .forms import KasirCreationForm, KasirUpdateForm

def owner_required(view_func):
    @login_required
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if request.user.role != 'owner':
            raise PermissionDenied(
                "Halaman ini hanya dapat diakses Owner."
            )

        return view_func(request, *args, **kwargs)

    return _wrapped_view




def login_view(request):

    if request.user.is_authenticated:

        if request.user.must_change_password:
            return redirect('password_change')

        return redirect('dashboard')

    if request.method == 'POST':

        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None and user.is_active:

            login(request, user)

            if user.must_change_password:
                return redirect('password_change')

            return redirect('dashboard')

        messages.error(
            request,
            'Username atau password salah.'
        )

    return render(request, 'accounts/login.html')


@login_required
def password_change_view(request):

    if not request.user.must_change_password:
        return redirect('dashboard')

    form = PasswordChangeForm(
        user=request.user,
        data=request.POST or None
    )

    if request.method == 'POST' and form.is_valid():

        user = form.save()

        user.must_change_password = False

        user.save(
            update_fields=['must_change_password']
        )

        update_session_auth_hash(request, user)

        messages.success(
            request,
            'Password berhasil diperbarui.'
        )

        return redirect('dashboard')

    return render(
        request,
        'accounts/password_change.html',
        {
            'form': form
        }
    )

@login_required
def dashboard_view(request):

    import json
    from datetime import timedelta
    from decimal import Decimal

    from django.db.models import (
        Sum,
        F,
        DecimalField,
        ExpressionWrapper
    )
    from django.db.models.functions import TruncDate
    from django.utils import timezone

    from apps.products.models import Product
    from apps.sales.models import Sale, SaleItem

    today = timezone.localdate()
    start_date = today - timedelta(days=6)

    is_owner = request.user.role == 'owner'

    # DATA PENJUALAN SESUAI ROLE
    if is_owner:
        sales = Sale.objects.all()
    else:
        sales = Sale.objects.filter(
            cashier=request.user
        )

    today_sales = sales.filter(
        created_at__date=today
    )

    # OMZET HARI INI
    total_revenue = (
        today_sales.aggregate(
            total=Sum('total_amount')
        )['total']
        or Decimal('0.00')
    )

    # JUMLAH TRANSAKSI
    transaction_count = today_sales.count()

    today_items = SaleItem.objects.filter(
        sale__in=today_sales
    )

    total_items_sold = (
        today_items.aggregate(
            total=Sum('quantity')
        )['total']
        or 0
    )

    # PERHITUNGAN HPP
    cost_expression = ExpressionWrapper(
        F('unit_cost') * F('quantity'),
        output_field=DecimalField(
            max_digits=24,
            decimal_places=6
        )
    )

    total_hpp = (
        today_items.aggregate(
            total=Sum(cost_expression)
        )['total']
        or Decimal('0.00')
    )

    gross_profit = total_revenue - total_hpp

    # DATA PRODUK
    active_products = Product.objects.filter(
        is_active=True
    )

    active_product_count = active_products.count()

    inventory_quantity = (
        active_products.aggregate(
            total=Sum('stock')
        )['total']
        or 0
    )

    # TRANSAKSI TERBARU
    recent_sales = (
        sales.select_related('cashier')
        .order_by('-created_at')[:8]
    )

    # =====================================
    # DATA GRAFIK 7 HARI TERAKHIR
    # =====================================

    daily_sales = list(
        sales.filter(
            created_at__date__gte=start_date,
            created_at__date__lte=today
        ).annotate(
            day=TruncDate('created_at')
        ).values(
            'day'
        ).annotate(
            omzet=Sum('total_amount')
        ).order_by('day')
    )

    revenue_map = {
        row['day']: row['omzet']
        for row in daily_sales
    }

    # REKAP HPP HARIAN
    daily_items = SaleItem.objects.filter(
        sale__created_at__date__gte=start_date,
        sale__created_at__date__lte=today
    )

    if not is_owner:
        daily_items = daily_items.filter(
            sale__cashier=request.user
        )

    daily_hpp_rows = daily_items.annotate(
        day=TruncDate('sale__created_at')
    ).values(
        'day'
    ).annotate(
        hpp=Sum(cost_expression)
    )

    hpp_map = {
        row['day']: row['hpp']
        for row in daily_hpp_rows
    }

    chart_labels = []
    chart_revenue = []
    chart_hpp = []
    chart_profit = []

    for day_offset in range(7):

        current_day = start_date + timedelta(
            days=day_offset
        )

        revenue = revenue_map.get(
            current_day,
            Decimal('0.00')
        )

        hpp = hpp_map.get(
            current_day,
            Decimal('0.00')
        )

        profit = revenue - hpp

        chart_labels.append(
            current_day.strftime('%d/%m')
        )

        chart_revenue.append(float(revenue))

        if is_owner:
            chart_hpp.append(float(hpp))
            chart_profit.append(float(profit))

    # DATA YANG DIKIRIM KE CHART.JS
    dashboard_chart_data = {
        'labels': chart_labels,
        'revenue': chart_revenue,
    }

    # Data keuangan hanya diberikan kepada Owner.
    if is_owner:

        dashboard_chart_data.update({
            'hpp': chart_hpp,
            'profit': chart_profit,
        })

    context = {
        'is_owner': is_owner,
        'today': today,

        'total_revenue': total_revenue,
        'gross_profit': gross_profit,
        'total_hpp': total_hpp,

        'transaction_count': transaction_count,
        'total_items_sold': total_items_sold,

        'active_product_count': active_product_count,
        'inventory_quantity': inventory_quantity,

        'recent_sales': recent_sales,

        'dashboard_chart_data': dashboard_chart_data,
    }

    return render(
        request,
        'accounts/dashboard.html',
        context
    )

@login_required
def logout_view(request):
    logout(request)
    return redirect('login')


@owner_required
def kasir_list_view(request):
    kasirs = User.objects.filter(
        role=User.Role.KASIR
    ).order_by('username')

    return render(
        request,
        'accounts/kasir_list.html',
        {'kasirs': kasirs}
    )


@owner_required
def kasir_create_view(request):
    if request.method == 'POST':
        form = KasirCreationForm(request.POST)

        if form.is_valid():
            kasir = form.save()

            messages.success(
                request,
                f'Akun Kasir {kasir.username} berhasil dibuat.'
            )

            return redirect('kasir_list')
    else:
        form = KasirCreationForm()

    return render(
        request,
        'accounts/kasir_form.html',
        {
            'form': form,
            'judul': 'Tambah Kasir',
            'tombol': 'Simpan'
        }
    )


@owner_required
def kasir_update_view(request, pk):
    kasir = get_object_or_404(
        User,
        pk=pk,
        role=User.Role.KASIR
    )

    if request.method == 'POST':
        form = KasirUpdateForm(
            request.POST,
            instance=kasir
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                f'Akun Kasir {kasir.username} berhasil diperbarui.'
            )

            return redirect('kasir_list')
    else:
        form = KasirUpdateForm(instance=kasir)

    return render(
        request,
        'accounts/kasir_form.html',
        {
            'form': form,
            'judul': f'Edit Kasir: {kasir.username}',
            'tombol': 'Simpan Perubahan'
        }
    )
