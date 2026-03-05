from django import forms

from .models import Order
from .preferences import status_choices


class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = [
            "user",
            "client_name",
            "phone",
            "date",
            "cake_type",
            "weight",
            "price",
            "prepayment",
            "status",
        ]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, language="en", **kwargs):
        super().__init__(*args, **kwargs)

        labels_ru = {
            "user": "Пользователь",
            "client_name": "Клиент",
            "phone": "Телефон",
            "date": "Дата",
            "cake_type": "Торт",
            "weight": "Вес (кг)",
            "price": "Цена",
            "prepayment": "Предоплата",
            "status": "Статус",
        }
        labels_en = {
            "user": "User",
            "client_name": "Client",
            "phone": "Phone",
            "date": "Date",
            "cake_type": "Cake",
            "weight": "Weight (kg)",
            "price": "Price",
            "prepayment": "Prepayment",
            "status": "Status",
        }
        labels_pt = {
            "user": "Usuário",
            "client_name": "Cliente",
            "phone": "Telefone",
            "date": "Data",
            "cake_type": "Bolo",
            "weight": "Peso (kg)",
            "price": "Preço",
            "prepayment": "Pré-pagamento",
            "status": "Estado",
        }

        labels_map = {
            "ru": labels_ru,
            "en": labels_en,
            "pt": labels_pt,
        }
        labels = labels_map.get(language, labels_en)

        for name, label in labels.items():
            self.fields[name].label = label

        self.fields["status"].choices = status_choices(language)

        for field in self.fields.values():
            css_class = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            current = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = f"{current} {css_class}".strip()
