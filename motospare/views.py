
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
