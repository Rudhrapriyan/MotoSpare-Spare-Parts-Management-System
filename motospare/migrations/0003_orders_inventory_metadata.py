import uuid
from django.db import migrations, models
import django.core.validators
import django.utils.timezone


def mark_existing_listings_unverified(apps, schema_editor):
    Product = apps.get_model("motospare", "MotorSparePart")
    Product.objects.all().update(is_genuine=False)


class Migration(migrations.Migration):
    dependencies = [("motospare", "0002_mca_enhancements")]
    operations = [
        migrations.AddField(model_name="motorsparepart", name="is_demo_data", field=models.BooleanField(default=False, help_text="Demo record; compatibility has not been independently verified")),
        migrations.RunPython(mark_existing_listings_unverified, migrations.RunPython.noop),
        migrations.AlterField(model_name="motorsparepart", name="is_genuine", field=models.BooleanField(default=False, help_text="Mark only after an administrator has checked the listing")),
        migrations.AlterField(model_name="motorsparepart", name="price", field=models.PositiveIntegerField()),
        migrations.AlterField(model_name="motorsparepart", name="product_picture", field=models.ImageField(blank=True, upload_to="upload/product/")),
        migrations.AddField(model_name="motorsparepart", name="created_at", field=models.DateTimeField(auto_now_add=True, default=django.utils.timezone.now), preserve_default=False),
        migrations.AddField(model_name="motorsparepart", name="updated_at", field=models.DateTimeField(auto_now=True)),
        migrations.AddIndex(model_name="motorsparepart", index=models.Index(fields=["vehicle_make", "vehicle_model"], name="motospare_fitment_idx")),
        migrations.AddIndex(model_name="motorsparepart", index=models.Index(fields=["part_category", "price"], name="motospare_category_price_idx")),
        migrations.CreateModel(name="CustomerOrder", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("order_number", models.CharField(editable=False, max_length=16, unique=True)),
            ("customer_name", models.CharField(max_length=120)), ("email", models.EmailField(max_length=254)),
            ("phone", models.CharField(max_length=20)), ("address_line", models.CharField(max_length=255)),
            ("city", models.CharField(max_length=100)), ("state", models.CharField(max_length=100)),
            ("postal_code", models.CharField(max_length=12)),
            ("shipping_method", models.CharField(choices=[("standard", "Standard"), ("express", "Express")], max_length=20)),
            ("payment_method", models.CharField(choices=[("cod", "Cash on delivery (demo)"), ("demo_upi", "UPI (demo only)")], default="cod", max_length=20)),
            ("subtotal", models.PositiveIntegerField(default=0)), ("shipping_fee", models.PositiveIntegerField(default=0)),
            ("total", models.PositiveIntegerField(default=0)),
            ("status", models.CharField(choices=[("placed", "Placed"), ("processing", "Processing"), ("shipped", "Shipped"), ("delivered", "Delivered"), ("cancelled", "Cancelled")], default="placed", max_length=20)),
            ("created_at", models.DateTimeField(default=django.utils.timezone.now)),
        ], options={"ordering": ["-created_at"]}),
        migrations.CreateModel(name="OrderItem", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("product_name", models.CharField(max_length=255)), ("brand", models.CharField(max_length=255)),
            ("unit_price", models.PositiveIntegerField()), ("quantity", models.PositiveIntegerField(validators=[django.core.validators.MinValueValidator(1)])),
            ("order", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="items", to="motospare.customerorder")),
            ("product", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="order_items", to="motospare.motorsparepart")),
        ]),
    ]
