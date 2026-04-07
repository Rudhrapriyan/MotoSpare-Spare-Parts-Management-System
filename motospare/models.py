from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from django.conf import settings
import uuid


class Vehicle(models.Model):
    """A vehicle that parts can be linked to."""
    make = models.CharField(max_length=100, help_text="Manufacturer, e.g. Honda")
    model = models.CharField(max_length=100, help_text="Model, e.g. SP 125")

    class Meta:
        ordering = ["make", "model"]
        constraints = [models.UniqueConstraint(fields=["make", "model"], name="motospare_vehicle_unique")]

    def __str__(self):
        return f"{self.make} {self.model}"


class MotorSparePart(models.Model):
    """Spare part catalogue item with vehicle fitment and inventory data."""
    part_name = models.CharField(max_length=255)
    brand = models.CharField(max_length=255, help_text="Part brand or manufacturer")
    vehicle_type = models.CharField(max_length=255, help_text="Bike, car, SUV, etc.")
    model_year = models.IntegerField()
    price = models.PositiveIntegerField()
    fluid_type = models.CharField(max_length=255, null=True, blank=True)
    product_picture = models.ImageField(upload_to="upload/product/", blank=True)
    vehicle = models.ForeignKey(Vehicle, null=True, blank=True, related_name="parts", on_delete=models.PROTECT, help_text="The vehicle this part fits")
    compatible_year_start = models.PositiveSmallIntegerField(null=True, blank=True, validators=[MinValueValidator(1980), MaxValueValidator(2035)])
    compatible_year_end = models.PositiveSmallIntegerField(null=True, blank=True, validators=[MinValueValidator(1980), MaxValueValidator(2035)])
    part_category = models.CharField(max_length=100, default="General")
    description = models.TextField(blank=True)
    stock_quantity = models.PositiveIntegerField(default=10, validators=[MinValueValidator(0)])
    is_genuine = models.BooleanField(default=False, help_text="Mark only after an administrator has checked the listing")
    is_demo_data = models.BooleanField(default=False, help_text="Demo record; compatibility has not been independently verified")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["part_name", "brand"]
        indexes = [models.Index(fields=["part_category", "price"], name="motospare_category_price_idx")]

    def __str__(self):
        return f"{self.part_name} ({self.brand})"

    @property
    def vehicle_make(self):
        return self.vehicle.make if self.vehicle else ""

    @property
    def vehicle_model(self):
        return self.vehicle.model if self.vehicle else ""

    @property
    def in_stock(self):
        return self.stock_quantity > 0

    def supports_vehicle_year(self, year):
        start = self.compatible_year_start or self.model_year
        end = self.compatible_year_end or self.model_year
        return start <= year <= end


class CustomerOrder(models.Model):
    STATUS_CHOICES = [("placed", "Placed"), ("processing", "Processing"), ("shipped", "Shipped"), ("delivered", "Delivered"), ("cancelled", "Cancelled")]
    PAYMENT_CHOICES = [("cod", "Cash on delivery (demo)"), ("demo_upi", "UPI (demo only)")]
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, related_name="orders", on_delete=models.SET_NULL)
    order_number = models.CharField(max_length=16, unique=True, editable=False)
    customer_name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    address_line = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=12)
    shipping_method = models.CharField(max_length=20, choices=[("standard", "Standard"), ("express", "Express")])
    payment_method = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default="cod")
    subtotal = models.PositiveIntegerField(default=0)
    shipping_fee = models.PositiveIntegerField(default=0)
    total = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="placed")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = "MS" + uuid.uuid4().hex[:10].upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.order_number} — {self.customer_name}"


class OrderItem(models.Model):
    order = models.ForeignKey(CustomerOrder, related_name="items", on_delete=models.CASCADE)
    product = models.ForeignKey(MotorSparePart, related_name="order_items", on_delete=models.PROTECT)
    product_name = models.CharField(max_length=255)
    brand = models.CharField(max_length=255)
    unit_price = models.PositiveIntegerField()
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    @property
    def line_total(self):
        return self.unit_price * self.quantity

    def __str__(self):
        return f"{self.product_name} × {self.quantity}"
