
from django.shortcuts import render, redirect
from django.http import JsonResponse
from .models import MotorSparePart

def index(request):
        # Fetch distinct values from the database
    distinct_years = MotorSparePart.objects.values_list('model_year', flat=True).distinct()
    distinct_fluid_types = MotorSparePart.objects.values_list('fluid_type', flat=True).distinct()
    distinct_prices = MotorSparePart.objects.values_list('price', flat=True).distinct()
    distinct_vehicle_types = MotorSparePart.objects.values_list('vehicle_type', flat=True).distinct()
    distinct_part_names = MotorSparePart.objects.values_list('part_name', flat=True).distinct()
    distinct_brands = MotorSparePart.objects.values_list('brand', flat=True).distinct()

    # Pass these values to the template
    context = {
        'model_year': distinct_years,
        'fluid_type': distinct_fluid_types,
        'price': distinct_prices,
        'vehicle_type': distinct_vehicle_types,
        'part_name': distinct_part_names,
        'brand': distinct_brands,
    }
    return render(request, 'motospare/index.html', context)


# views.py (update the view to handle form submission)
def search(request):
    # Get form data
    model_year = request.GET.get('model_year')
    fluid_type = request.GET.get('fluid_type')
    brand = request.GET.get('brand')
    part_name = request.GET.get('part_name')
    vehicle_type = request.GET.get('vehicle_type')
    price = request.GET.get('price')

    # Filter the cars based on the provided parameters
    cars = MotorSparePart.objects.all()

    if model_year and model_year != "default":
        cars = cars.filter(model_year=int(model_year))  # Ensure integer comparison
    if fluid_type and fluid_type != "default":
        cars = cars.filter(fluid_type__iexact=fluid_type)  # Case-insensitive match
    if brand and brand != "default":
        cars = cars.filter(brand__iexact=brand)
    if part_name and part_name != "default":
        cars = cars.filter(part_name__icontains=part_name)  # Partial match
    if vehicle_type and vehicle_type != "default":
        cars = cars.filter(vehicle_type__iexact=vehicle_type)
    if price and price != "default":
        try:
            cars = cars.filter(price=int(price))  # Ensure integer comparison
        except ValueError:
            pass

    for car in cars:
        if car.product_picture:
            car.image_url = car.product_picture.url
        else:
            car.image_url = None

    return render(request, 'motospare/product-index.html', {'cars': cars})


def checkout(request):
    cart = request.session.get('cart', {})  # Get cart from session (default to empty)
    
    total_price = sum(item['price'] * item['quantity'] for item in cart.values())  # Calculate total price

    return render(request, 'motospare/checkout.html', {'cart': cart, 'total_price': total_price})



def add_to_cart(request):
    id = request.GET.get('part_id')  # Get item ID from request
    quantity = int(request.GET.get('quantity', 1))  # Default to 1 if not provided

    if 'cart' not in request.session:
        request.session['cart'] = {}  # Initialize cart

    cart = request.session['cart']

    if id in cart:
        cart[id]['quantity'] += quantity  # Increase quantity
    else:
        try:
            part = MotorSparePart.objects.get(id=id)
            cart[id] = {
                'part_name': part.part_name,
                'brand': part.brand,
                'vehicle_type': part.vehicle_type,
                'price': part.price,
                'quantity': quantity,
            }
        except MotorSparePart.DoesNotExist:
            return JsonResponse({'error': 'Item not found'}, status=404)

    request.session['cart'] = cart  # Save cart in session
    request.session.modified = True  # Mark session as modified

    return JsonResponse({'message': 'Item added', 'cart': cart})



def clear_cart(request):
    request.session['cart'] = {}  # Clear cart session
    request.session.modified = True  # Ensure session updates
    return redirect('home')  # Redirect to home page