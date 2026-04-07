from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path
from . import views
from .forms import LoginForm

urlpatterns = [
    path("", views.index, name="home"),
    path("search/", views.search, name="search"),
    path("product/<int:pk>/", views.product_detail, name="product_detail"),
    path("fitment/", views.fitment_finder, name="fitment_finder"),
    path("fitment/options/", views.fitment_options, name="fitment_options"),
    path("checkout/", views.checkout, name="checkout"),
    path("add-to-cart/", views.add_to_cart, name="add_to_cart"),
    path("cart/update/<int:part_id>/", views.update_cart, name="update_cart"),
    path("cart/remove/<int:part_id>/", views.remove_from_cart, name="remove_from_cart"),
    path("cart/clear/", views.clear_cart, name="clear_cart"),
    path("place-order/", views.place_order, name="place_order"),
    path("orders/lookup/", views.order_lookup, name="order_lookup"),
    path("orders/", views.my_orders, name="my_orders"),
    path("account/signup/", views.signup, name="signup"),
    path("account/login/", LoginView.as_view(
        template_name="motospare/account.html", authentication_form=LoginForm,
        redirect_authenticated_user=True, extra_context={"heading": "Log in"}), name="login"),
    path("account/logout/", LogoutView.as_view(), name="logout"),
    path("operations/", views.dashboard, name="dashboard"),
]
