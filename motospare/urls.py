from django.urls import path
from . import views


urlpatterns = [
    path('', views.index, name="home"), #page url
    path('search/',views.search, name="search"),#page url
    path('checkout/',views.checkout, name="checkout"),#page url
]
