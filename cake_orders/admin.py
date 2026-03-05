from django.contrib import admin
from .models import Order


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "client_name",
        "phone",
        "cake_type",
        "weight",
        "price",
        "status",
        "date",
    )

    list_filter = (
        "status",
        "date",
    )

    search_fields = (
        "client_name",
        "phone",
        "cake_type",
    )

    list_editable = (
        "status",
    )

    ordering = ("-date",)