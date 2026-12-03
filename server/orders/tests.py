"""Order tests: identity required, total and stock computed by the server, the last unit, only my orders."""
from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from catalog.models import Category, Product

from .models import Order


class OrderApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.ana = User.objects.create_user("ana", password="x")
        cls.beto = User.objects.create_user("beto", password="x")
        books = Category.objects.create(name="Libros")
        cls.book = Product.objects.create(category=books, name="Libro", price=Decimal("10.00"), stock=5)
        cls.last = Product.objects.create(category=books, name="Último", price=Decimal("50.00"), stock=1)

    def order(self, user, items):
        self.client.force_authenticate(user)
        return self.client.post("/api/orders/", {"items": items}, format="json")

    def test_orders_require_identity(self):
        self.assertEqual(self.client.get("/api/orders/").status_code, status.HTTP_401_UNAUTHORIZED)
        response = self.client.post("/api/orders/", {"items": [{"product_id": self.book.id, "quantity": 1}]}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_server_computes_total_with_its_prices_and_discounts_stock(self):
        response = self.order(self.ana, [{"product_id": self.book.id, "quantity": 2, "unit_price": "0.01"}])
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        body = response.json()
        self.assertEqual(body["status"], "pending")
        self.assertEqual(body["total"], "20.00")
        self.assertEqual(body["items"][0]["unit_price"], "10.00")
        self.book.refresh_from_db()
        self.assertEqual(self.book.stock, 3)

    def test_the_last_unit_only_one_order_wins(self):
        first = self.order(self.ana, [{"product_id": self.last.id, "quantity": 1}])
        second = self.order(self.beto, [{"product_id": self.last.id, "quantity": 1}])
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("No hay stock suficiente", second.json()["detail"])
        self.last.refresh_from_db()
        self.assertEqual(self.last.stock, 0)
        self.assertEqual(Order.objects.count(), 1)

    def test_a_failed_order_changes_nothing(self):
        response = self.order(self.ana, [{"product_id": self.book.id, "quantity": 1}, {"product_id": self.last.id, "quantity": 2}])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.book.refresh_from_db()
        self.assertEqual(self.book.stock, 5)
        self.assertEqual(Order.objects.count(), 0)

    def test_validation_of_lines(self):
        self.assertEqual(self.order(self.ana, []).status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.order(self.ana, [{"product_id": self.book.id, "quantity": 0}]).status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.order(self.ana, [{"product_id": 999, "quantity": 1}]).status_code, status.HTTP_400_BAD_REQUEST)

    def test_my_orders_lists_only_my_orders(self):
        self.order(self.ana, [{"product_id": self.book.id, "quantity": 1}])
        self.order(self.beto, [{"product_id": self.book.id, "quantity": 1}])
        self.client.force_authenticate(self.ana)
        mine = self.client.get("/api/orders/").json()
        self.assertEqual(len(mine), 1)
        other_id = Order.objects.get(user=self.beto).id
        self.assertEqual(self.client.get(f"/api/orders/{other_id}/").status_code, status.HTTP_404_NOT_FOUND)


class OrderSecurityTests(APITestCase):
    """Step 8 (total computed by the server) and step 9 (no access to another user's order)."""

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.ana = User.objects.create_user("ana", password="x")
        cls.beto = User.objects.create_user("beto", password="x")
        cat = Category.objects.create(name="Hogar")
        cls.cup = Product.objects.create(category=cat, name="Taza", price=Decimal("45.00"), stock=10)

    def test_a_manipulated_total_and_price_are_ignored(self):
        self.client.force_authenticate(self.ana)
        payload = {"total": "0.01", "items": [{"product_id": self.cup.id, "quantity": 2, "unit_price": "0.01"}]}
        response = self.client.post("/api/orders/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.json()["total"], "90.00")
        self.assertEqual(Order.objects.get().total, Decimal("90.00"))

    def test_another_users_order_answers_404(self):
        self.client.force_authenticate(self.beto)
        beto_order = self.client.post("/api/orders/", {"items": [{"product_id": self.cup.id, "quantity": 1}]}, format="json").json()["id"]
        self.client.force_authenticate(self.ana)
        self.assertEqual(self.client.get(f"/api/orders/{beto_order}/").status_code, status.HTTP_404_NOT_FOUND)
