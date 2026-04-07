from decimal import Decimal
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction
from django.db.models import Q, Sum, Count
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404, resolve_url
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import ensure_csrf_cookie
from .models import MotorSparePart, CustomerOrder, OrderItem, Vehicle
from .forms import SignupForm


def _cart(request):
    return request.session.get("cart", {})


def _cart_count(request):
    return sum(int(row.get("quantity", 0)) for row in _cart(request).values())


def index(request):
    products = MotorSparePart.objects.all()
    featured = products.filter(stock_quantity__gt=0).order_by("-created_at")[:8]
    categories = products.values("part_category").annotate(total=Count("id")).order_by("part_category")
    context = {
        "featured_products": featured,
        "categories": categories,
        "product_count": products.count(),
        "brand_count": products.values("brand").distinct().count(),
        "cart_count": _cart_count(request),
    }
    return render(request, "motospare/index.html", context)


def search(request):
    products = MotorSparePart.objects.select_related("vehicle")
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    vehicle_type = request.GET.get("vehicle_type", "").strip()
    brand = request.GET.get("brand", "").strip()
    max_price = request.GET.get("max_price", "").strip()
    in_stock = request.GET.get("in_stock", "") == "1"
    if query:
        products = products.filter(Q(part_name__icontains=query) | Q(brand__icontains=query) | Q(description__icontains=query) | Q(vehicle__make__icontains=query) | Q(vehicle__model__icontains=query))
    if category:
        products = products.filter(part_category__iexact=category)
    if vehicle_type:
        products = products.filter(vehicle_type__iexact=vehicle_type)
    if brand:
        products = products.filter(brand__iexact=brand)
    if max_price:
        try:
            products = products.filter(price__lte=max(0, int(max_price)))
        except ValueError:
            messages.warning(request, "Please enter a valid maximum price.")
    if in_stock:
        products = products.filter(stock_quantity__gt=0)
    context = {
        "products": products, "query": query, "selected_category": category,
        "selected_vehicle_type": vehicle_type, "selected_brand": brand,
        "max_price": max_price, "in_stock": in_stock,
        "categories": MotorSparePart.objects.values_list("part_category", flat=True).distinct().order_by("part_category"),
        "vehicle_types": MotorSparePart.objects.values_list("vehicle_type", flat=True).distinct().order_by("vehicle_type"),
        "brands": MotorSparePart.objects.values_list("brand", flat=True).distinct().order_by("brand"),
        "cart_count": _cart_count(request),
    }
    return render(request, "motospare/product-index.html", context)


def product_detail(request, pk):
    product = get_object_or_404(MotorSparePart, pk=pk)
    related = MotorSparePart.objects.filter(part_category=product.part_category).exclude(pk=pk)[:4]
    return render(request, "motospare/product-detail.html", {"product": product, "related": related, "cart_count": _cart_count(request)})


def _models_for(make):
    """Models of this make that have at least one part."""
    return Vehicle.objects.filter(make__iexact=make, parts__isnull=False).values_list("model", flat=True).distinct().order_by("model")


@ensure_csrf_cookie
def fitment_finder(request):
    products = MotorSparePart.objects.exclude(vehicle=None).select_related("vehicle")
    makes = Vehicle.objects.filter(parts__isnull=False).values_list("make", flat=True).distinct().order_by("make")
    selected_make = request.GET.get("make", "").strip()
    selected_model = request.GET.get("model", "").strip()
    year_raw = request.GET.get("year", "").strip()
    models = _models_for(selected_make)
    years = []
    if selected_make and selected_model:
        for part in products.filter(vehicle__make__iexact=selected_make, vehicle__model__iexact=selected_model):
            start = part.compatible_year_start or part.model_year
            end = part.compatible_year_end or part.model_year
            years.extend(range(max(1980, start), min(2035, end) + 1))
        years = sorted(set(years), reverse=True)
    results = MotorSparePart.objects.none()
    error = ""
    searched = bool(request.GET)
    if searched:
        if not (selected_make and selected_model and year_raw):
            error = "Select a vehicle make, model and year before searching."
        else:
            try:
                year = int(year_raw)
                if year < 1980 or year > 2035:
                    raise ValueError
                candidates = products.filter(vehicle__make__iexact=selected_make, vehicle__model__iexact=selected_model)
                matching_ids = [p.pk for p in candidates if p.supports_vehicle_year(year)]
                results = candidates.filter(pk__in=matching_ids, stock_quantity__gt=0)
            except ValueError:
                error = "Enter a model year between 1980 and 2035."
    return render(request, "motospare/fitment.html", {
        "vehicle_makes": makes, "vehicle_models": models, "available_years": years,
        "selected_make": selected_make, "selected_model": selected_model,
        "selected_year": year_raw, "results": results, "error": error,
        "searched": searched, "cart_count": _cart_count(request),
    })



def fitment_options(request):
    """Small JSON endpoint used to populate make/model/year dropdowns."""
    make = request.GET.get("make", "").strip()
    model = request.GET.get("model", "").strip()
    models = list(_models_for(make))
    years = set()
    if make and model:
        for part in MotorSparePart.objects.filter(vehicle__make__iexact=make, vehicle__model__iexact=model):
            years.update(range(max(1980, part.compatible_year_start or part.model_year), min(2035, part.compatible_year_end or part.model_year) + 1))
    return JsonResponse({"models": models, "years": sorted(years, reverse=True)})


def checkout(request):
    cart = _cart(request)
    rows = []
    subtotal = 0
    valid_cart = {}
    for key, item in cart.items():
        try:
            product = MotorSparePart.objects.get(pk=int(key))
            quantity = max(0, int(item.get("quantity", 0)))
        except (MotorSparePart.DoesNotExist, ValueError, TypeError):
            continue
        if quantity and product.stock_quantity:
            quantity = min(quantity, product.stock_quantity)
            line_total = product.price * quantity
            rows.append({"product": product, "quantity": quantity, "line_total": line_total})
            subtotal += line_total
            valid_cart[str(product.pk)] = {"part_name": product.part_name, "brand": product.brand, "price": product.price, "quantity": quantity}
    request.session["cart"] = valid_cart
    request.session.modified = True
    return render(request, "motospare/checkout.html", {"rows": rows, "subtotal": subtotal, "cart_count": _cart_count(request)})


@require_POST
def add_to_cart(request):
    part_id = request.POST.get("part_id")
    try:
        quantity = int(request.POST.get("quantity", 1))
        if quantity < 1 or quantity > 20:
            raise ValueError
    except (ValueError, TypeError):
        return JsonResponse({"error": "Quantity must be between 1 and 20."}, status=400)
    part = get_object_or_404(MotorSparePart, pk=part_id)
    if part.stock_quantity < 1:
        return JsonResponse({"error": "This item is currently out of stock."}, status=400)
    cart = _cart(request).copy()
    key = str(part.pk)
    existing = int(cart.get(key, {}).get("quantity", 0))
    if existing + quantity > part.stock_quantity:
        return JsonResponse({"error": f"Only {part.stock_quantity} item(s) are available. Already in cart: {existing}."}, status=400)
    cart[key] = {"part_name": part.part_name, "brand": part.brand, "price": part.price, "quantity": existing + quantity}
    request.session["cart"] = cart
    request.session.modified = True
    return JsonResponse({"message": "Added to cart", "cart_count": _cart_count(request)})


@require_POST
def update_cart(request, part_id):
    cart = _cart(request).copy()
    key = str(part_id)
    if key not in cart:
        messages.error(request, "That item is not in your cart.")
        return redirect("checkout")
    try:
        quantity = int(request.POST.get("quantity", "1"))
        product = get_object_or_404(MotorSparePart, pk=part_id)
        if quantity < 1 or quantity > product.stock_quantity:
            raise ValueError
    except (ValueError, TypeError):
        messages.error(request, "Quantity must be at least 1 and cannot exceed available stock.")
        return redirect("checkout")
    cart[key]["quantity"] = quantity
    request.session["cart"] = cart
    request.session.modified = True
    messages.success(request, "Cart updated.")
    return redirect("checkout")


@require_POST
def remove_from_cart(request, part_id):
    cart = _cart(request).copy()
    cart.pop(str(part_id), None)
    request.session["cart"] = cart
    request.session.modified = True
    messages.success(request, "Item removed from cart.")
    return redirect("checkout")


@require_POST
def clear_cart(request):
    request.session["cart"] = {}
    request.session.modified = True
    messages.success(request, "Your cart has been cleared.")
    return redirect("checkout")


@require_POST
@transaction.atomic
def place_order(request):
    if not request.user.is_authenticated:
        return redirect_to_login(resolve_url("checkout"))  # back to the cart, not to this POST-only page
    cart = _cart(request)
    if not cart:
        messages.error(request, "Your cart is empty.")
        return redirect("checkout")
    required = ["customer_name", "email", "phone", "address_line", "city", "state", "postal_code", "shipping_method", "payment_method"]
    data = {field: request.POST.get(field, "").strip() for field in required}
    if any(not data[field] for field in required):
        messages.error(request, "Please complete all required checkout fields.")
        return redirect("checkout")
    if data["shipping_method"] not in ("standard", "express") or data["payment_method"] not in ("cod", "demo_upi"):
        messages.error(request, "Choose a valid shipping and demo payment option.")
        return redirect("checkout")
    items = []
    subtotal = 0
    # Sorted: every order locks parts in the same order, so two orders cannot deadlock.
    for key, cart_item in sorted(cart.items()):
        try:
            product = MotorSparePart.objects.select_for_update().get(pk=int(key))
            quantity = int(cart_item.get("quantity", 0))
        except (MotorSparePart.DoesNotExist, ValueError, TypeError):
            messages.error(request, "A product in your cart is no longer available. Please review your cart.")
            return redirect("checkout")
        if quantity < 1 or product.stock_quantity < quantity:
            messages.error(request, f"Insufficient stock for {product.part_name}. Please update your cart.")
            return redirect("checkout")
        subtotal += product.price * quantity
        items.append((product, quantity))
    shipping_fee = 99 if data["shipping_method"] == "express" else (0 if subtotal >= 1999 else 49)
    order = CustomerOrder.objects.create(
        customer=request.user,
        customer_name=data["customer_name"], email=data["email"], phone=data["phone"],
        address_line=data["address_line"], city=data["city"], state=data["state"], postal_code=data["postal_code"],
        shipping_method=data["shipping_method"], payment_method=data["payment_method"], subtotal=subtotal,
        shipping_fee=shipping_fee, total=subtotal + shipping_fee,
    )
    for product, quantity in items:
        OrderItem.objects.create(order=order, product=product, product_name=product.part_name, brand=product.brand, unit_price=product.price, quantity=quantity)
        product.stock_quantity -= quantity
        product.save(update_fields=["stock_quantity", "updated_at"])
    request.session["cart"] = {}
    request.session.modified = True
    return render(request, "motospare/order-success.html", {"order": order})


def signup(request):
    next_url = request.POST.get("next") or request.GET.get("next", "")
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        next_url = resolve_url(settings.LOGIN_REDIRECT_URL)  # never redirect to another website
    if request.user.is_authenticated:
        return redirect(next_url)
    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())  # the session cart is kept
        return redirect(next_url)
    return render(request, "motospare/account.html", {"form": form, "heading": "Create account", "is_signup": True, "next": next_url})


@login_required
def my_orders(request):
    orders = request.user.orders.prefetch_related("items")  # only this customer's orders
    return render(request, "motospare/my-orders.html", {"orders": orders})


def order_lookup(request):
    order = None
    error = ""
    if request.method == "POST":
        number = request.POST.get("order_number", "").strip().upper()
        email = request.POST.get("email", "").strip()
        order = CustomerOrder.objects.filter(order_number=number, email__iexact=email).prefetch_related("items").first()
        if not order:
            error = "No order matched that order number and email."
    return render(request, "motospare/order-lookup.html", {"order": order, "error": error})


@staff_member_required
def dashboard(request):
    products = MotorSparePart.objects.all()
    orders = CustomerOrder.objects.all()
    return render(request, "motospare/dashboard.html", {
        "product_count": products.count(), "low_stock_count": products.filter(stock_quantity__lte=5).count(),
        "order_count": orders.count(), "revenue": orders.exclude(status="cancelled").aggregate(total=Sum("total"))["total"] or 0,
        "recent_orders": orders[:8], "low_stock_products": products.filter(stock_quantity__lte=5).order_by("stock_quantity")[:8],
    })
