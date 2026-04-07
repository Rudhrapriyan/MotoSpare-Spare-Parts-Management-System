from django.db import migrations, models
import django.core.validators


class Migration(migrations.Migration):
    dependencies = [("motospare", "0001_initial")]
    operations = [
        migrations.AddField(model_name="motorsparepart", name="vehicle_make", field=models.CharField(blank=True, default="", help_text="Vehicle manufacturer, e.g. Honda", max_length=100)),
        migrations.AddField(model_name="motorsparepart", name="vehicle_model", field=models.CharField(blank=True, default="", help_text="Vehicle model, e.g. Activa 6G", max_length=100)),
        migrations.AddField(model_name="motorsparepart", name="compatible_year_start", field=models.PositiveSmallIntegerField(blank=True, null=True)),
        migrations.AddField(model_name="motorsparepart", name="compatible_year_end", field=models.PositiveSmallIntegerField(blank=True, null=True)),
        migrations.AddField(model_name="motorsparepart", name="part_category", field=models.CharField(default="General", max_length=100)),
        migrations.AddField(model_name="motorsparepart", name="description", field=models.TextField(blank=True)),
        migrations.AddField(model_name="motorsparepart", name="stock_quantity", field=models.PositiveIntegerField(default=10, validators=[django.core.validators.MinValueValidator(0)])),
        migrations.AddField(model_name="motorsparepart", name="is_genuine", field=models.BooleanField(default=True, help_text="Admin-verified genuine listing")),
    ]
