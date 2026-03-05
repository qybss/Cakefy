from django.contrib.auth.models import User
from django.db import models


class Order(models.Model):
    STATUS_CHOICES = [
        ("new", "Новый"),
        ("in_progress", "В работе"),
        ("done", "Готов"),
        ("delivered", "Выдан"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    client_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    date = models.DateField()
    cake_type = models.CharField(max_length=100)
    weight = models.DecimalField(max_digits=5, decimal_places=2)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    prepayment = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="new")

    def __str__(self):
        return f"{self.client_name} - {self.cake_type}"
