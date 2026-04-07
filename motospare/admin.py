from django.contrib import admin
from .models import MotorSparePart, CustomerOrder, OrderItem, Vehicle


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ("make", "model")
    list_filter = ("make",)
    search_fields = ("make", "model")


@admin.register(MotorSparePart)
class MotorSparePartAdmin(admin.ModelAdmin):
    list_display = ("part_name", "brand", "vehicle", "price", "stock_quantity", "is_genuine", "is_demo_data")
    list_filter = ("brand", "vehicle_type", "part_category", "is_genuine", "is_demo_data")
    search_fields = ("part_name", "brand", "vehicle__make", "vehicle__model", "description")
    autocomplete_fields = ("vehicle",)
    list_select_related = ("vehicle",)
    list_editable = ("price", "stock_quantity", "is_genuine")
    list_per_page = 25
    fieldsets = (
        ("Product details", {"fields": ("part_name", "brand", "part_category", "description", "product_picture")}),
        ("Vehicle compatibility", {"fields": ("vehicle_type", "vehicle", "model_year", "compatible_year_start", "compatible_year_end", "fluid_type")}),
        ("Inventory and listing verification", {"fields": ("price", "stock_quantity", "is_genuine", "is_demo_data")}),
    )


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "product_name", "brand", "unit_price", "quantity")


@admin.register(CustomerOrder)
class CustomerOrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "customer_name", "email", "total", "status", "created_at")
    list_filter = ("status", "shipping_method", "payment_method", "created_at")
    search_fields = ("order_number", "customer_name", "email", "phone")
    list_editable = ("status",)
    readonly_fields = ("customer", "order_number", "created_at", "subtotal", "shipping_fee", "total")
    inlines = [OrderItemInline]
    list_per_page = 25
