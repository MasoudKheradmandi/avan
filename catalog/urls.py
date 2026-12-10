from django.urls import path

from . import views

app_name = 'catalog'

urlpatterns = [
    path('', views.home_view, name='home'),
    path('products/', views.product_list_view, name='product_list'),
    path('section/<str:section_slug>/', views.product_list_view, name='section_detail'),
    path(
        'clothing/',
        views.product_list_view,
        {'section_slug': 'clothing'},
        name='clothing_list',
    ),
    path(
        'accessories/',
        views.product_list_view,
        {'section_slug': 'accessory'},
        name='accessory_list',
    ),
    path('category/<str:category_slug>/', views.product_list_view, name='category_detail'),
    path('product/<str:slug>/', views.product_detail_view, name='product_detail'),
]
