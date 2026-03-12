from django.urls import path
from . import views


urlpatterns = [
    path('', views.index, name="home"), #page url
    path('search/',views.search, name="search"),#page url
    path('checkout/',views.checkout, name="checkout"),#page url
    path('add_to_cart/', views.add_to_cart, name='add_to_cart'), #save cart items in single session
    path('clear-cart/', views.clear_cart, name='clear_cart'), #clear cart items after order sucessfull popup
]








