
from django.urls import path
from . import views


urlpatterns = [

    path(
        'transaksi/',
        views.sale_create_view,
        name='sale_create'
    ),

    path(
        'riwayat-transaksi/',
        views.sale_history_view,
        name='sale_history'
    ),

    path(
        'detail-transaksi/<int:pk>/',
        views.sale_detail_view,
        name='sale_detail'
    ),

    path(
        'laporan-penjualan/',
        views.sales_report_view,
        name='sales_report'
    ),

path(
    'laporan-keuangan/',
    views.financial_report_view,
    name='financial_report'
),

]
