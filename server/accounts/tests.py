"""JWT tests: obtain, use with Bearer, refresh, expiry and the closed default."""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from catalog.models import Category, Product


class JwtTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.password = "clave-solo-de-prueba"
        cls.ana = get_user_model().objects.create_user("ana", password=cls.password, first_name="Ana")
        cls.staff = get_user_model().objects.create_user("tienda", password=cls.password, is_staff=True)
        cls.category = Category.objects.create(name="Libros")

    def login(self, username="ana"):
        return self.client.post("/api/auth/token/", {"username": username, "password": self.password}, format="json")

    def test_login_returns_access_refresh_and_identity(self):
        response = self.login()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(set(response.json()), {"access", "refresh", "user"})
        self.assertEqual(response.json()["user"]["username"], "ana")
        self.assertNotIn("password", response.json()["user"])

    def test_wrong_credentials_are_rejected(self):
        response = self.client.post("/api/auth/token/", {"username": "ana", "password": "otra"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.json()["detail"], "Usuario o contraseña incorrectos.")

    def test_orders_without_and_with_bearer(self):
        self.assertEqual(self.client.get("/api/orders/").status_code, status.HTTP_401_UNAUTHORIZED)
        access = self.login().json()["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        self.assertEqual(self.client.get("/api/orders/").status_code, status.HTTP_200_OK)

    def test_refresh_gives_a_new_access_token(self):
        refresh = self.login().json()["refresh"]
        response = self.client.post("/api/auth/token/refresh/", {"refresh": refresh}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.json()['access']}")
        self.assertEqual(self.client.get("/api/auth/me/").json()["username"], "ana")

    def test_an_expired_access_token_is_rejected(self):
        token = AccessToken.for_user(self.ana)
        token.set_exp(lifetime=-timedelta(seconds=1))
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        response = self.client.get("/api/orders/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.json()["code"], "token_not_valid")

    def test_an_invalid_refresh_token_is_rejected(self):
        response = self.client.post("/api/auth/token/refresh/", {"refresh": "no-es-un-token"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_catalog_is_public_but_writes_are_staff_only(self):
        self.assertEqual(self.client.get("/api/products/").status_code, status.HTTP_200_OK)
        payload = {"name": "X", "price": "1.00", "stock": 1, "category_id": self.category.id}
        self.assertEqual(self.client.post("/api/products/", payload, format="json").status_code, status.HTTP_401_UNAUTHORIZED)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.login('ana').json()['access']}")
        self.assertEqual(self.client.post("/api/products/", payload, format="json").status_code, status.HTTP_403_FORBIDDEN)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.login('tienda').json()['access']}")
        self.assertEqual(self.client.post("/api/products/", payload, format="json").status_code, status.HTTP_201_CREATED)
