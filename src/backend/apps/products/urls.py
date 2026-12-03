
from django.urls import path
from . import views


urlpatterns = [
    # MANAJEMEN PRODUK
    path(
        'produk/',
        views.product_list_view,
        name='product_list'
    ),
    path(
        'produk/tambah/',
        views.product_create_view,
        name='product_create'
    ),
    path(
        'produk/<int:pk>/edit/',
        views.product_update_view,
        name='product_update'
    ),
    path(
        'produk/<int:pk>/hapus/',
        views.product_delete_view,
        name='product_delete'
    ),

    # MANAJEMEN STOK
    path(
        'stok/penyesuaian/',
        views.stock_adjustment_view,
        name='stock_adjustment'
    ),
    path(
        'stok/riwayat/',
        views.stock_history_view,
        name='stock_history'
    ),
]
