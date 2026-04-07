from django.core.management.base import BaseCommand
from django.db import transaction
from pathlib import Path
from django.conf import settings
from motospare.models import MotorSparePart, Vehicle

# These records are synthetic catalogue fixtures for local demonstrations.
# Compatibility ranges are intentionally labelled as unverified demo data.
VEHICLES = [
    ("Honda", "SP 125", "Bike", 2020, 2026),
    ("Honda", "Shine 125", "Bike", 2019, 2026),
    ("Honda", "Unicorn", "Bike", 2018, 2026),
    ("Honda", "Activa 6G", "Scooter", 2020, 2026),
    ("Honda", "Dio", "Scooter", 2019, 2026),
    ("TVS", "Apache RTR 160", "Bike", 2018, 2026),
    ("TVS", "Apache RTR 200 4V", "Bike", 2017, 2026),
    ("TVS", "Raider 125", "Bike", 2021, 2026),
    ("TVS", "Jupiter 125", "Scooter", 2021, 2026),
    ("TVS", "Ntorq 125", "Scooter", 2018, 2026),
    ("Bajaj", "Pulsar 150", "Bike", 2018, 2026),
    ("Bajaj", "Pulsar NS200", "Bike", 2017, 2026),
    ("Bajaj", "Pulsar N160", "Bike", 2022, 2026),
    ("Bajaj", "Platina 110", "Bike", 2018, 2026),
    ("Hero", "Splendor Plus", "Bike", 2018, 2026),
    ("Hero", "HF Deluxe", "Bike", 2018, 2026),
    ("Hero", "Xtreme 160R", "Bike", 2020, 2026),
    ("Yamaha", "FZ-S FI", "Bike", 2018, 2026),
    ("Yamaha", "R15 V4", "Bike", 2021, 2026),
    ("Royal Enfield", "Classic 350", "Bike", 2021, 2026),
    ("Royal Enfield", "Hunter 350", "Bike", 2022, 2026),
    ("Suzuki", "Access 125", "Scooter", 2018, 2026),
    ("Suzuki", "Gixxer SF", "Bike", 2019, 2026),
    ("Maruti Suzuki", "Swift", "Car", 2018, 2026),
    ("Maruti Suzuki", "Baleno", "Car", 2019, 2026),
    ("Maruti Suzuki", "Brezza", "Car", 2022, 2026),
    ("Hyundai", "i20", "Car", 2020, 2026),
    ("Hyundai", "Creta", "SUV", 2020, 2026),
    ("Hyundai", "Venue", "SUV", 2019, 2026),
    ("Tata", "Nexon", "SUV", 2017, 2026),
    ("Tata", "Punch", "SUV", 2021, 2026),
    ("Tata", "Tiago", "Car", 2016, 2026),
    ("Mahindra", "Scorpio-N", "SUV", 2022, 2026),
    ("Mahindra", "XUV 3XO", "SUV", 2024, 2026),
    ("Toyota", "Glanza", "Car", 2019, 2026),
    ("Toyota", "Innova Crysta", "MPV", 2016, 2026),
    ("Kia", "Seltos", "SUV", 2019, 2026),
    ("Kia", "Sonet", "SUV", 2020, 2026),
    ("Renault", "Kwid", "Car", 2015, 2026),
    ("Honda", "City", "Car", 2014, 2026),
]

PARTS = [
    ("Brake Pad Set", "Braking", 549, 1499),
    ("Brake Shoe Set", "Braking", 399, 999),
    ("Engine Air Filter", "Filters", 249, 899),
    ("Oil Filter", "Filters", 149, 599),
    ("Cabin Air Filter", "Filters", 299, 999),
    ("Spark Plug", "Ignition", 99, 499),
    ("Ignition Coil", "Ignition", 399, 1799),
    ("Drive Chain Kit", "Drivetrain", 799, 3499),
    ("Clutch Plate Set", "Drivetrain", 599, 2999),
    ("Engine Oil 1L", "Lubricants", 299, 799),
    ("Coolant 1L", "Fluids", 199, 699),
    ("Wiper Blade Pair", "Exterior", 299, 999),
    ("Headlamp Bulb", "Electrical", 149, 799),
    ("Tail Lamp Assembly", "Electrical", 499, 2499),
    ("Battery", "Electrical", 1199, 6999),
    ("Front Shock Absorber", "Suspension", 899, 4999),
    ("Rear Shock Absorber", "Suspension", 999, 5999),
    ("Wheel Bearing Kit", "Wheels", 249, 1499),
    ("Tyre Valve Kit", "Wheels", 99, 399),
    ("Fuel Filter", "Fuel System", 199, 899),
    ("Fuel Pump Assembly", "Fuel System", 999, 5999),
    ("Radiator Hose Set", "Cooling", 249, 1299),
    ("Thermostat Kit", "Cooling", 299, 1499),
    ("Side Mirror", "Body & Exterior", 299, 1999),
    ("Door Handle", "Body & Exterior", 199, 999),
    ("Horn Set", "Electrical", 199, 899),
    ("Fuses Assortment", "Electrical", 99, 399),
    ("Throttle Cable", "Controls", 149, 699),
    ("Clutch Cable", "Controls", 149, 699),
    ("Gasket Set", "Engine", 299, 1799),
]
BRANDS = ["MotoCore", "RoadForge", "AutoPure", "ClearView", "TorqueLine"]

SVG_BY_CATEGORY = {
    "Braking": "braking.svg", "Filters": "filters.svg", "Ignition": "ignition.svg",
    "Drivetrain": "drivetrain.svg", "Lubricants": "fluids.svg", "Fluids": "fluids.svg",
    "Exterior": "exterior.svg", "Body & Exterior": "exterior.svg", "Electrical": "electrical.svg",
    "Suspension": "suspension.svg", "Wheels": "wheels.svg", "Fuel System": "filters.svg",
    "Cooling": "fluids.svg", "Controls": "drivetrain.svg", "Engine": "drivetrain.svg",
}

class Command(BaseCommand):
    help = "Create a labelled 250-item demonstration catalogue for local fitment and shopping tests."

    @transaction.atomic
    def handle(self, *args, **options):
        demo_dir = Path(settings.MEDIA_ROOT) / "demo-catalogue"
        demo_dir.mkdir(parents=True, exist_ok=True)
        self._write_original_placeholders(demo_dir)
        target = 250
        existing = MotorSparePart.objects.filter(is_demo_data=True).count()
        demo_count = existing
        created = 0
        skipped = 0
        # Interleave models so the first run covers many vehicle models instead of
        # filling the catalogue with one make before moving to the next.
        for part_index, (part_name, category, low_price, high_price) in enumerate(PARTS):
            for vehicle_index, (make, model, vehicle_type, first_year, last_year) in enumerate(VEHICLES):
                if demo_count >= target:
                    break
                vehicle, _ = Vehicle.objects.get_or_create(make=make, model=model)
                brand = BRANDS[(vehicle_index + part_index) % len(BRANDS)]
                unique_name = f"{part_name} — {model} Sample"
                lookup = {
                    "part_name": unique_name, "brand": brand,
                    "vehicle": vehicle,
                    "is_demo_data": True,
                }
                if MotorSparePart.objects.filter(**lookup).exists():
                    skipped += 1
                    continue
                price_span = max(1, high_price - low_price)
                price = low_price + ((vehicle_index * 37 + part_index * 53) % (price_span + 1))
                category_image = SVG_BY_CATEGORY.get(category, "drivetrain.svg")
                data = {
                    **lookup,
                    "vehicle_type": vehicle_type,
                    "model_year": last_year,
                    "compatible_year_start": first_year,
                    "compatible_year_end": last_year,
                    "price": price,
                    "part_category": category,
                    "stock_quantity": 2 + ((vehicle_index + part_index) % 24),
                    "product_picture": f"demo-catalogue/{category_image}",
                    "fluid_type": "Engine oil" if category == "Lubricants" else ("Coolant" if category == "Fluids" else ""),
                    "description": (
                        f"Sample catalogue entry for the MotoSpare academic demonstration. "
                        f"Vehicle selection shown: {make} {model} ({first_year}–{last_year}). "
                        "This is synthetic demo data, not a manufacturer-confirmed fitment. "
                        "Confirm the OEM part number, dimensions and official fitment before real-world purchase or installation."
                    ),
                    "is_genuine": False,
                }
                MotorSparePart.objects.create(**data)
                created += 1
                demo_count += 1
            if demo_count >= target:
                break
        total = MotorSparePart.objects.filter(is_demo_data=True).count()
        makes = MotorSparePart.objects.filter(is_demo_data=True).exclude(vehicle=None).values("vehicle__make").distinct().count()
        models = MotorSparePart.objects.filter(is_demo_data=True).exclude(vehicle=None).values("vehicle__model").distinct().count()
        self.stdout.write(self.style.SUCCESS(
            f"Demo catalogue complete: {total} demo products available; {created} created this run. "
            f"Vehicle makes: {makes}; models: {models}. Existing non-demo products were preserved."
        ))
        self.stdout.write(self.style.WARNING(
            "Compatibility ranges and sample prices are for software demonstration only. "
            "They are not verified OEM fitment data or retail quotations."
        ))

    def _write_original_placeholders(self, directory):
        # Original vector artwork created for this project; no third-party image assets used.
        designs = {
            "braking.svg": ("Brake components", "M8 12h8l2 4-2 4H8l-2-4z", "#b94d3a"),
            "filters.svg": ("Filters", "M7 7h10l-1 10H8z", "#3f7892"),
            "ignition.svg": ("Ignition", "M12 4v7m-3-3 3 3 3-3M8 15h8l-1 5H9z", "#b88935"),
            "drivetrain.svg": ("Drive components", "M12 5a7 7 0 1 0 0 14a7 7 0 1 0 0-14M12 9v6m-3-3h6", "#627080"),
            "fluids.svg": ("Automotive fluids", "M12 4c-2 4-5 6-5 10a5 5 0 0 0 10 0c0-4-3-6-5-10z", "#4b8d79"),
            "exterior.svg": ("Exterior components", "M5 14l2-5h10l2 5v4H5zM7 18v2m10-2v2", "#8069a5"),
            "electrical.svg": ("Electrical components", "M13 3 7 13h5l-1 8 6-11h-5z", "#b88935"),
            "suspension.svg": ("Suspension", "M8 4v4l8 8v4m-8-8 8-8m-8 8h8", "#5f8291"),
            "wheels.svg": ("Wheel components", "M12 4a8 8 0 1 0 0 16a8 8 0 1 0 0-16m0 4v8m-4-4h8", "#626a75"),
        }
        for filename, (label, path, accent) in designs.items():
            target = directory / filename
            if target.exists():
                continue
            target.write_text(
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 420" role="img" aria-label="{label}">'
                f'<rect width="640" height="420" rx="22" fill="#f1f3f5"/>'
                f'<circle cx="320" cy="190" r="105" fill="#ffffff" stroke="#d8dde2" stroke-width="4"/>'
                f'<path d="{path}" fill="none" stroke="{accent}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>'
                f'<text x="320" y="350" text-anchor="middle" font-family="Arial,sans-serif" font-size="24" fill="#26313a">{label}</text>'
                '</svg>', encoding="utf-8"
            )
