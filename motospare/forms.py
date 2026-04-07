from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.db.models import Q

from .models import MotorSparePart


class ProfileForm(forms.ModelForm):
    class Meta:
        model = MotorSparePart
        fields = ['part_name', 'brand', 'vehicle_type', 'model_year', 'price', 'fluid_type', 'product_picture']


class _Styled:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"


class SignupForm(_Styled, UserCreationForm):
    """Customers log in with their email, so it is also saved as the username."""
    first_name = forms.CharField(label="Full name", max_length=120)
    email = forms.EmailField(label="Email", max_length=150)

    class Meta:
        model = User
        fields = ("first_name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(Q(username__iexact=email) | Q(email__iexact=email)).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        self.instance.username = self.cleaned_data["email"]
        return super().save(commit)


class LoginForm(_Styled, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Email"

    def clean_username(self):
        name = self.cleaned_data["username"]
        return name.lower() if "@" in name else name  # staff usernames keep their case
