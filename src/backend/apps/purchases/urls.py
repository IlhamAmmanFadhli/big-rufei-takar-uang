
from django.urls import path
from . import views


urlpatterns = [
    path(
        'pembelian/',
        views.purchase_create_view,
        name='purchase_create'
    ),
]
