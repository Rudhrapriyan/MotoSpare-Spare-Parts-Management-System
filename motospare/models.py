from django.db import models

class MotorSparePart(models.Model):
    part_name = models.CharField(max_length=255)
    brand = models.CharField(max_length=255)
    vehicle_type = models.CharField(max_length=255)
    model_year = models.IntegerField()
    price = models.IntegerField()
    fluid_type = models.CharField(max_length=255, null=True, blank=True)
    product_picture = models.ImageField(upload_to='upload/product/')

    def __str__(self):
        return f'{self.part_name} ({self.brand})'


