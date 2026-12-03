
from django.urls import path
from . import views



urlpatterns = [
    path('', views.login_view, name='login'),

    path(
        'password/change/',
        views.password_change_view,
        name='password_change'
    ),

    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('logout/', views.logout_view, name='logout'),

    # Manajemen Pengguna Kasir (Owner)
    path(
        'pengguna/kasir/',
        views.kasir_list_view,
        name='kasir_list'
    ),
    path(
        'pengguna/kasir/tambah/',
        views.kasir_create_view,
        name='kasir_create'
    ),
    path(
        'pengguna/kasir/<int:pk>/edit/',
        views.kasir_update_view,
        name='kasir_update'
    ),
]
