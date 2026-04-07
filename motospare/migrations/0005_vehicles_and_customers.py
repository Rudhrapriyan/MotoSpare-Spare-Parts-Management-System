from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def text_to_vehicles(apps, schema_editor):
    """Turn each part's make/model text into a linked Vehicle row."""
    Part = apps.get_model("motospare", "MotorSparePart")
    Vehicle = apps.get_model("motospare", "Vehicle")
    for part in Part.objects.exclude(vehicle_make="", vehicle_model=""):
        vehicle, _ = Vehicle.objects.get_or_create(make=part.vehicle_make, model=part.vehicle_model)
        Part.objects.filter(pk=part.pk).update(vehicle=vehicle)


def vehicles_to_text(apps, schema_editor):
    Part = apps.get_model("motospare", "MotorSparePart")
    for part in Part.objects.exclude(vehicle=None).select_related("vehicle"):
        Part.objects.filter(pk=part.pk).update(vehicle_make=part.vehicle.make, vehicle_model=part.vehicle.model)


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("motospare", "0004_sync_model_options"),
    ]
    operations = [
        migrations.CreateModel(name="Vehicle", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("make", models.CharField(help_text="Manufacturer, e.g. Honda", max_length=100)),
            ("model", models.CharField(help_text="Model, e.g. SP 125", max_length=100)),
        ], options={
            "ordering": ["make", "model"],
            "constraints": [models.UniqueConstraint(fields=("make", "model"), name="motospare_vehicle_unique")],
        }),
        migrations.AddField(model_name="motorsparepart", name="vehicle", field=models.ForeignKey(
            blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="parts",
            to="motospare.vehicle", help_text="The vehicle this part fits")),
        migrations.AddField(model_name="customerorder", name="customer", field=models.ForeignKey(
            blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="orders",
            to=settings.AUTH_USER_MODEL)),
        migrations.RunPython(text_to_vehicles, vehicles_to_text),
        migrations.RemoveIndex(model_name="motorsparepart", name="motospare_fitment_idx"),
        migrations.RemoveField(model_name="motorsparepart", name="vehicle_make"),
        migrations.RemoveField(model_name="motorsparepart", name="vehicle_model"),
    ]
