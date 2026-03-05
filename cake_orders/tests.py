from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Order


class OrderSecurityTests(TestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(username="alice", password="pass12345")
        self.user_b = User.objects.create_user(username="bob", password="pass12345")

        self.order_a = Order.objects.create(
            user=self.user_a,
            client_name="Alice Client",
            phone="+111",
            date=date(2026, 3, 7),
            cake_type="Chocolate",
            weight=Decimal("1.50"),
            price=Decimal("100.00"),
            prepayment=Decimal("20.00"),
            status="new",
        )
        self.order_b = Order.objects.create(
            user=self.user_b,
            client_name="Bob Client",
            phone="+222",
            date=date(2026, 3, 8),
            cake_type="Vanilla",
            weight=Decimal("2.00"),
            price=Decimal("120.00"),
            prepayment=Decimal("30.00"),
            status="in_progress",
        )

    def test_calendar_shows_only_current_user_orders(self):
        self.client.login(username="alice", password="pass12345")

        response = self.client.get(reverse("calendar"))

        self.assertEqual(response.status_code, 200)
        content = response.content.decode("utf-8")
        self.assertIn("Alice Client", content)
        self.assertNotIn("Bob Client", content)

    def test_user_cannot_edit_other_users_order(self):
        self.client.login(username="alice", password="pass12345")

        response = self.client.get(reverse("order_edit", kwargs={"pk": self.order_b.pk}))

        self.assertEqual(response.status_code, 404)

    def test_order_create_assigns_current_user(self):
        self.client.login(username="alice", password="pass12345")

        response = self.client.post(
            reverse("order_create"),
            data={
                "client_name": "New Client",
                "phone": "+333",
                "date": "2026-03-09",
                "cake_type": "Red Velvet",
                "weight": "1.25",
                "price": "90.00",
                "prepayment": "15.00",
                "status": "new",
            },
        )

        self.assertEqual(response.status_code, 302)
        created = Order.objects.get(client_name="New Client")
        self.assertEqual(created.user, self.user_a)
