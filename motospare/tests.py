from threading import Barrier, Thread

from django.contrib.auth.models import User
from django.db import connection
from django.db.models import ProtectedError
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse
from .models import MotorSparePart, CustomerOrder, OrderItem, Vehicle


ORDER = {
    "customer_name": "Demo Customer", "email": "demo@example.com", "phone": "9876543210",
    "address_line": "12 Test Street", "city": "Chennai", "state": "Tamil Nadu", "postal_code": "600001",
    "shipping_method": "standard", "payment_method": "cod",
}


class MotoSpareFeatureTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("ravi@example.com", "ravi@example.com", "Spare#Parts9", first_name="Ravi")
        self.part = MotorSparePart.objects.create(
            part_name="Brake Pad", brand="DemoBrand", vehicle_type="Bike", model_year=2022,
            price=850, vehicle=Vehicle.objects.create(make="Honda", model="SP 125"),
            compatible_year_start=2021, compatible_year_end=2024, stock_quantity=3,
            part_category="Braking", is_demo_data=True, is_genuine=False,
        )

    def test_fitment_finder_returns_compatible_part(self):
        response = self.client.get(reverse("fitment_finder"), {"make":"Honda", "model":"SP 125", "year":"2023"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Brake Pad")

    def test_fitment_finder_excludes_incompatible_year(self):
        response = self.client.get(reverse("fitment_finder"), {"make":"Honda", "model":"SP 125", "year":"2025"})
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Brake Pad")

    def test_fitment_options_lists_models_and_years(self):
        response = self.client.get(reverse("fitment_options"), {"make":"Honda", "model":"SP 125"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("SP 125", response.json()["models"])
        self.assertIn(2023, response.json()["years"])

    def test_cart_rejects_quantity_above_stock(self):
        response = self.client.post(reverse("add_to_cart"), {"part_id":self.part.pk, "quantity":"4"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.json())

    def test_cart_adds_valid_quantity(self):
        response = self.client.post(reverse("add_to_cart"), {"part_id":self.part.pk, "quantity":"2"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["cart_count"], 2)

    def test_search_filters_by_query(self):
        response = self.client.get(reverse("search"), {"q":"Brake Pad"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Brake Pad")

    def test_order_creates_record_and_reduces_stock(self):
        self.client.force_login(self.user)
        self.client.post(reverse("add_to_cart"), {"part_id":self.part.pk, "quantity":"2"})
        response = self.client.post(reverse("place_order"), {
            "customer_name":"Demo Customer", "email":"demo@example.com", "phone":"9876543210",
            "address_line":"12 Test Street", "city":"Chennai", "state":"Tamil Nadu", "postal_code":"600001",
            "shipping_method":"standard", "payment_method":"cod",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(CustomerOrder.objects.count(), 1)
        self.assertEqual(OrderItem.objects.count(), 1)
        self.part.refresh_from_db()
        self.assertEqual(self.part.stock_quantity, 1)
        self.assertContains(response, "ORDER CREATED")

    def test_order_cannot_exceed_current_stock(self):
        self.client.force_login(self.user)
        self.client.post(reverse("add_to_cart"), {"part_id":self.part.pk, "quantity":"3"})
        self.part.stock_quantity = 1
        self.part.save()
        response = self.client.post(reverse("place_order"), {
            "customer_name":"Demo Customer", "email":"demo@example.com", "phone":"9876543210",
            "address_line":"12 Test Street", "city":"Chennai", "state":"Tamil Nadu", "postal_code":"600001",
            "shipping_method":"standard", "payment_method":"cod",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(CustomerOrder.objects.count(), 0)

    def test_guest_must_log_in_to_order_and_keeps_cart(self):
        self.client.post(reverse("add_to_cart"), {"part_id": self.part.pk, "quantity": "2"})
        response = self.client.post(reverse("place_order"), ORDER)
        self.assertRedirects(response, reverse("login") + "?next=" + reverse("checkout"))
        self.assertEqual(CustomerOrder.objects.count(), 0)
        response = self.client.post(reverse("login"), {"username": "Ravi@Example.com", "password": "Spare#Parts9", "next": reverse("checkout")}, follow=True)
        self.assertContains(response, "Place demo order")
        self.assertEqual(self.client.session["cart"][str(self.part.pk)]["quantity"], 2)

    def test_wrong_password_is_refused(self):
        response = self.client.post(reverse("login"), {"username": "ravi@example.com", "password": "wrong"})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_signup_creates_customer_with_hashed_password(self):
        data = {"first_name": "Priya", "email": "Priya@Example.com", "password1": "Clutch#Cable7", "password2": "Clutch#Cable7"}
        self.assertRedirects(self.client.post(reverse("signup"), data), reverse("home"))
        user = User.objects.get(username="priya@example.com")
        self.assertNotEqual(user.password, "Clutch#Cable7")
        self.assertTrue(user.check_password("Clutch#Cable7"))
        self.assertFalse(user.is_staff)
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)

    def test_signup_rejects_used_email_and_outside_redirect(self):
        data = {"first_name": "R", "email": "RAVI@example.com", "password1": "Clutch#Cable7", "password2": "Clutch#Cable7"}
        self.assertContains(self.client.post(reverse("signup"), data), "already exists")
        data.update(email="new@example.com", next="https://evil.example/")
        self.assertRedirects(self.client.post(reverse("signup"), data), reverse("home"))

    def test_customers_see_only_their_own_orders(self):
        self.client.force_login(self.user)
        self.client.post(reverse("add_to_cart"), {"part_id": self.part.pk, "quantity": "1"})
        self.client.post(reverse("place_order"), ORDER)
        order = CustomerOrder.objects.get()
        self.assertEqual(order.customer, self.user)
        self.assertContains(self.client.get(reverse("my_orders")), order.order_number)
        other = Client()
        self.assertRedirects(other.get(reverse("my_orders")), reverse("login") + "?next=" + reverse("my_orders"))
        other.force_login(User.objects.create_user("priya@example.com"))
        self.assertNotContains(other.get(reverse("my_orders")), order.order_number)

    def test_vehicle_with_parts_cannot_be_deleted(self):
        with self.assertRaises(ProtectedError):
            self.part.vehicle.delete()


class LastItemTests(TransactionTestCase):
    """Uses real commits, so MySQL row locks are really tested."""

    def test_two_customers_cannot_buy_the_same_last_item(self):
        part = MotorSparePart.objects.create(part_name="Horn", brand="B", vehicle_type="Bike", model_year=2022, price=100, stock_quantity=1)
        clients = []
        for name in ("a@example.com", "b@example.com"):
            client = Client()
            client.force_login(User.objects.create_user(name))
            client.post(reverse("add_to_cart"), {"part_id": part.pk, "quantity": "1"})
            clients.append(client)
        barrier, codes = Barrier(2), []

        def buy(client):
            try:
                barrier.wait()
                codes.append(client.post(reverse("place_order"), ORDER).status_code)
            finally:
                connection.close()

        threads = [Thread(target=buy, args=(client,)) for client in clients]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        part.refresh_from_db()
        self.assertEqual(sorted(codes), [200, 302])
        self.assertEqual(part.stock_quantity, 0)
        self.assertEqual(CustomerOrder.objects.count(), 1)
