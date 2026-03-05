from django import forms
from .models import MotorSparePart

class ProfileForm(forms.ModelForm):
    class Meta:
        model = MotorSparePart
        fields = ['part_name', 'brand', 'vehicle_type', 'model_year', 'price', 'fluid_type', 'product_picture']