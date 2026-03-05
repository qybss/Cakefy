from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .ai_client import ai_enabled, generate_ai_reply
from .forms import OrderForm
from .models import Order
from .preferences import (
    CURRENCY_OPTIONS,
    LANGUAGE_OPTIONS,
    format_money,
    pick_currency,
    pick_lang,
    status_choices,
    status_label,
    tr,
)


def _common_context(request):
    lang = pick_lang(request)
    currency = pick_currency(request)
    return {
        "lang": lang,
        "currency": currency,
        "language_options": LANGUAGE_OPTIONS,
        "currency_options": CURRENCY_OPTIONS,
        "app_name": "Cakefy",
    }


def _decorate_orders(orders, lang, currency):
    rows = []
    for order in orders:
        rows.append(
            {
                "obj": order,
                "status_label": status_label(order.status, lang),
                "price_display": format_money(order.price, currency),
            }
        )
    return rows


def _chat_help(lang):
    return tr(
        lang,
        "Я могу помочь с заказами. Примеры: 'сводка', 'сегодня', 'статусы', 'топ тортов'.",
        "I can help with orders. Try: 'summary', 'today', 'statuses', 'top cakes'.",
        "Posso ajudar com pedidos. Tente: 'resumo', 'hoje', 'estados', 'top bolos'.",
    )


def _build_ai_system_prompt(lang, currency, user):
    user_orders = Order.objects.filter(user=user)
    total_orders = user_orders.count()
    total_profit = user_orders.aggregate(total=Sum("price"))["total"] or 0
    today = timezone.localdate()
    today_orders = user_orders.filter(date=today).count()

    language_name = {"ru": "Russian", "en": "English", "pt": "Portuguese"}.get(lang, "English")

    return (
        "You are Cakefy assistant for cake orders CRM. "
        f"Respond in {language_name}. "
        "Keep answers short and practical. "
        "Use business context and order data when useful. "
        "Never invent order records. "
        "The data belongs only to current authenticated user. "
        f"Current stats: total_orders={total_orders}, today_orders={today_orders}, total_revenue={format_money(total_profit, currency)}."
    )


def _chat_reply(message, lang, currency, history, user):
    text = (message or "").strip()
    if not text:
        return _chat_help(lang)

    if ai_enabled():
        ai_text = generate_ai_reply(
            message=text,
            system_prompt=_build_ai_system_prompt(lang, currency, user),
            history=history,
        )
        if ai_text:
            return ai_text

    normalized = text.lower()
    today = timezone.localdate()
    user_orders = Order.objects.filter(user=user)

    if any(token in normalized for token in ["help", "помощ", "ajuda"]):
        return _chat_help(lang)

    if any(token in normalized for token in ["summary", "свод", "resumo", "report", "отчет", "relatorio"]):
        total_orders = user_orders.count()
        total_profit = user_orders.aggregate(total=Sum("price"))["total"] or 0
        today_orders = user_orders.filter(date=today).count()
        delivered = user_orders.filter(status="delivered").count()

        return tr(
            lang,
            f"Сводка: заказов {total_orders}, сегодня {today_orders}, выдано {delivered}, сумма {format_money(total_profit, currency)}.",
            f"Summary: {total_orders} orders, {today_orders} today, {delivered} delivered, total {format_money(total_profit, currency)}.",
            f"Resumo: {total_orders} pedidos, {today_orders} hoje, {delivered} entregues, total {format_money(total_profit, currency)}.",
        )

    if any(token in normalized for token in ["today", "сегодня", "hoje"]):
        orders = user_orders.filter(date=today).order_by("id")
        if not orders.exists():
            return tr(
                lang,
                "На сегодня заказов нет.",
                "There are no orders for today.",
                "Nao ha pedidos para hoje.",
            )

        names = ", ".join([f"{o.client_name} ({o.cake_type})" for o in orders[:5]])
        return tr(
            lang,
            f"Заказы на сегодня ({orders.count()}): {names}.",
            f"Today's orders ({orders.count()}): {names}.",
            f"Pedidos de hoje ({orders.count()}): {names}.",
        )

    if any(token in normalized for token in ["status", "статус", "статусы", "estado", "estados"]):
        counts = user_orders.values("status").annotate(c=Count("id")).order_by("status")
        if not counts:
            return tr(
                lang,
                "Пока нет заказов.",
                "No orders yet.",
                "Ainda nao ha pedidos.",
            )

        parts = [f"{status_label(row['status'], lang)}: {row['c']}" for row in counts]
        return tr(
            lang,
            "Статусы: " + ", ".join(parts) + ".",
            "Statuses: " + ", ".join(parts) + ".",
            "Estados: " + ", ".join(parts) + ".",
        )

    if any(token in normalized for token in ["top", "луч", "popular", "mais"]):
        top = (
            user_orders.values("cake_type")
            .annotate(c=Count("id"))
            .order_by("-c", "cake_type")[:3]
        )
        if not top:
            return tr(
                lang,
                "Недостаточно данных для топа тортов.",
                "Not enough data for top cakes.",
                "Dados insuficientes para top bolos.",
            )

        parts = [f"{row['cake_type']} ({row['c']})" for row in top]
        return tr(
            lang,
            "Топ тортов: " + ", ".join(parts) + ".",
            "Top cakes: " + ", ".join(parts) + ".",
            "Top bolos: " + ", ".join(parts) + ".",
        )

    upcoming = user_orders.filter(date__gte=today).order_by("date", "id")[:3]
    if upcoming:
        hint = ", ".join([f"{o.date}: {o.client_name}" for o in upcoming])
        return tr(
            lang,
            f"Я понял запрос, но лучше уточнить. Ближайшие заказы: {hint}.",
            f"I got your request, but please be more specific. Upcoming orders: {hint}.",
            f"Entendi, mas seja mais especifico. Proximos pedidos: {hint}.",
        )

    return _chat_help(lang)


def signup_view(request):
    if request.user.is_authenticated:
        return redirect("main_menu")

    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("main_menu")
    else:
        form = UserCreationForm()

    return render(request, "signup.html", {"form": form, "app_name": "Cakefy"})


@login_required
def chatbot_view(request):
    common = _common_context(request)
    lang = common["lang"]

    history = request.session.get("chat_history", [])

    if request.method == "POST":
        if request.POST.get("action") == "clear":
            history = []
        else:
            message = request.POST.get("message", "").strip()
            if message:
                reply = _chat_reply(message, lang, common["currency"], history, request.user)
                history.append({"role": "user", "text": message})
                history.append({"role": "assistant", "text": reply})
                history = history[-20:]

        request.session["chat_history"] = history
        return redirect(f"/chatbot/?lang={common['lang']}&currency={common['currency']}")

    if not history:
        history = [{"role": "assistant", "text": _chat_help(lang)}]

    context = {
        **common,
        "title": tr(lang, "AI-чат", "AI Chat", "Chat AI"),
        "page_title": tr(lang, "AI-чат Cakefy", "Cakefy AI Chat", "Chat AI do Cakefy"),
        "menu_link": tr(lang, "В меню", "Menu", "Menu"),
        "dashboard_link": tr(lang, "Дашборд", "Dashboard", "Painel"),
        "calendar_link": tr(lang, "Календарь", "Calendar", "Calendario"),
        "logout_button": tr(lang, "Выйти", "Logout", "Sair"),
        "language_label": tr(lang, "Язык", "Language", "Idioma"),
        "currency_label": tr(lang, "Валюта", "Currency", "Moeda"),
        "apply_button": tr(lang, "Применить", "Apply", "Aplicar"),
        "input_placeholder": tr(
            lang,
            "Спроси про заказы...",
            "Ask about orders...",
            "Pergunte sobre pedidos...",
        ),
        "send_button": tr(lang, "Отправить", "Send", "Enviar"),
        "clear_button": tr(lang, "Очистить чат", "Clear chat", "Limpar chat"),
        "ai_mode": tr(
            lang,
            "Режим: OpenAI API" if ai_enabled() else "Режим: локальный fallback",
            "Mode: OpenAI API" if ai_enabled() else "Mode: local fallback",
            "Modo: OpenAI API" if ai_enabled() else "Modo: fallback local",
        ),
        "history": history,
    }
    return render(request, "chatbot.html", context)


@login_required
def main_menu(request):
    common = _common_context(request)
    lang = common["lang"]

    context = {
        **common,
        "title": tr(lang, "Главное меню", "Main Menu", "Menu Principal"),
        "menu_title": "Cakefy",
        "menu_subtitle": tr(
            lang,
            "Выберите раздел для работы с заказами",
            "Choose where to continue",
            "Escolha para onde continuar",
        ),
        "dashboard_button": tr(lang, "Дашборд", "Dashboard", "Painel"),
        "calendar_button": tr(lang, "Календарь", "Calendar", "Calendario"),
        "new_order_button": tr(lang, "Новый заказ", "New Order", "Novo Pedido"),
        "chatbot_button": tr(lang, "AI-чат", "AI Chat", "Chat AI"),
        "language_label": tr(lang, "Язык", "Language", "Idioma"),
        "currency_label": tr(lang, "Валюта", "Currency", "Moeda"),
        "apply_button": tr(lang, "Применить", "Apply", "Aplicar"),
        "logout_button": tr(lang, "Выйти", "Logout", "Sair"),
    }
    return render(request, "main_menu.html", context)


@login_required
def calendar_view(request):
    common = _common_context(request)
    lang = common["lang"]

    status = request.GET.get("status", "")
    date_from = request.GET.get("date_from", "")
    date_to = request.GET.get("date_to", "")
    query = request.GET.get("q", "").strip()

    orders = Order.objects.filter(user=request.user)

    if status:
        orders = orders.filter(status=status)
    if date_from:
        orders = orders.filter(date__gte=date_from)
    if date_to:
        orders = orders.filter(date__lte=date_to)
    if query:
        orders = orders.filter(
            Q(client_name__icontains=query)
            | Q(phone__icontains=query)
            | Q(cake_type__icontains=query)
        )

    orders = orders.order_by("date", "id")

    context = {
        **common,
        "orders": _decorate_orders(orders, common["lang"], common["currency"]),
        "status_choices": status_choices(lang),
        "filters": {
            "status": status,
            "date_from": date_from,
            "date_to": date_to,
            "q": query,
        },
        "title": tr(lang, "Календарь заказов", "Orders Calendar", "Calendario de Pedidos"),
        "orders_title": tr(lang, "Заказы на торты", "Cake Orders", "Pedidos de Bolos"),
        "dashboard_link": tr(lang, "На дашборд", "Dashboard", "Painel"),
        "chatbot_link": tr(lang, "AI-чат", "AI Chat", "Chat AI"),
        "menu_link": tr(lang, "В меню", "Menu", "Menu"),
        "new_order": tr(lang, "Новый заказ", "New Order", "Novo Pedido"),
        "status_label_text": tr(lang, "Статус", "Status", "Estado"),
        "from_label": tr(lang, "От", "From", "De"),
        "to_label": tr(lang, "До", "To", "Ate"),
        "search_label": tr(lang, "Поиск", "Search", "Pesquisar"),
        "search_placeholder": tr(
            lang,
            "Клиент, телефон, торт",
            "Client, phone, cake",
            "Cliente, telefone, bolo",
        ),
        "filter_button": tr(lang, "Фильтр", "Filter", "Filtrar"),
        "reset_button": tr(lang, "Сброс", "Reset", "Limpar"),
        "date_header": tr(lang, "Дата", "Date", "Data"),
        "client_header": tr(lang, "Клиент", "Client", "Cliente"),
        "phone_header": tr(lang, "Телефон", "Phone", "Telefone"),
        "cake_header": tr(lang, "Торт", "Cake", "Bolo"),
        "price_header": tr(lang, "Цена", "Price", "Preco"),
        "actions_header": tr(lang, "Действия", "Actions", "Acoes"),
        "edit_button": tr(lang, "Редактировать", "Edit", "Editar"),
        "empty_text": tr(
            lang,
            "По фильтру ничего не найдено.",
            "No orders found for this filter.",
            "Nenhum pedido encontrado para este filtro.",
        ),
        "all_statuses": tr(lang, "Все", "All", "Todos"),
        "language_label": tr(lang, "Язык", "Language", "Idioma"),
        "currency_label": tr(lang, "Валюта", "Currency", "Moeda"),
        "apply_button": tr(lang, "Применить", "Apply", "Aplicar"),
        "logout_button": tr(lang, "Выйти", "Logout", "Sair"),
    }
    return render(request, "calendar.html", context)


@login_required
def dashboard(request):
    common = _common_context(request)
    lang = common["lang"]
    currency = common["currency"]

    user_orders = Order.objects.filter(user=request.user)
    total_orders = user_orders.count()
    total_profit = user_orders.aggregate(total=Sum("price"))["total"] or 0
    orders = user_orders.order_by("-date", "-id")[:10]

    context = {
        **common,
        "total_orders": total_orders,
        "total_profit_display": format_money(total_profit, currency),
        "orders": _decorate_orders(orders, lang, currency),
        "title": tr(lang, "Дашборд заказов", "Orders Dashboard", "Painel de Pedidos"),
        "dashboard_title": tr(lang, "Дашборд заказов", "Orders Dashboard", "Painel de Pedidos"),
        "open_calendar": tr(lang, "Открыть календарь", "Open Calendar", "Abrir Calendario"),
        "chatbot_link": tr(lang, "AI-чат", "AI Chat", "Chat AI"),
        "menu_link": tr(lang, "В меню", "Menu", "Menu"),
        "new_order": tr(lang, "Новый заказ", "New Order", "Novo Pedido"),
        "total_orders_title": tr(lang, "Всего заказов", "Total orders", "Total de pedidos"),
        "total_amount_title": tr(lang, "Сумма заказов", "Total amount", "Valor total"),
        "latest_orders": tr(lang, "Последние заказы", "Latest orders", "Pedidos recentes"),
        "date_header": tr(lang, "Дата", "Date", "Data"),
        "client_header": tr(lang, "Клиент", "Client", "Cliente"),
        "cake_header": tr(lang, "Торт", "Cake", "Bolo"),
        "price_header": tr(lang, "Цена", "Price", "Preco"),
        "status_header": tr(lang, "Статус", "Status", "Estado"),
        "actions_header": tr(lang, "Действия", "Actions", "Acoes"),
        "edit_button": tr(lang, "Редактировать", "Edit", "Editar"),
        "empty_text": tr(lang, "Пока нет заказов.", "No orders yet.", "Ainda nao ha pedidos."),
        "language_label": tr(lang, "Язык", "Language", "Idioma"),
        "currency_label": tr(lang, "Валюта", "Currency", "Moeda"),
        "apply_button": tr(lang, "Применить", "Apply", "Aplicar"),
        "logout_button": tr(lang, "Выйти", "Logout", "Sair"),
    }
    return render(request, "dashboard.html", context)


@login_required
def order_create(request):
    common = _common_context(request)
    lang = common["lang"]

    if request.method == "POST":
        form = OrderForm(request.POST, language=lang)
        if form.is_valid():
            order = form.save(commit=False)
            order.user = request.user
            order.save()
            return redirect("calendar")
    else:
        form = OrderForm(language=lang)

    context = {
        **common,
        "form": form,
        "page_title": tr(lang, "Новый заказ", "New order", "Novo pedido"),
        "back_to_calendar": tr(
            lang,
            "Назад к календарю",
            "Back to calendar",
            "Voltar ao calendario",
        ),
        "chatbot_link": tr(lang, "AI-чат", "AI Chat", "Chat AI"),
        "menu_link": tr(lang, "В меню", "Menu", "Menu"),
        "save_button": tr(lang, "Сохранить", "Save", "Guardar"),
        "cancel_button": tr(lang, "Отмена", "Cancel", "Cancelar"),
        "language_label": tr(lang, "Язык", "Language", "Idioma"),
        "currency_label": tr(lang, "Валюта", "Currency", "Moeda"),
        "apply_button": tr(lang, "Применить", "Apply", "Aplicar"),
        "logout_button": tr(lang, "Выйти", "Logout", "Sair"),
    }
    return render(request, "order_form.html", context)


@login_required
def order_edit(request, pk):
    common = _common_context(request)
    lang = common["lang"]
    order = get_object_or_404(Order, pk=pk, user=request.user)

    if request.method == "POST":
        form = OrderForm(request.POST, instance=order, language=lang)
        if form.is_valid():
            form.save()
            return redirect("calendar")
    else:
        form = OrderForm(instance=order, language=lang)

    context = {
        **common,
        "form": form,
        "page_title": tr(lang, "Редактировать заказ", "Edit order", "Editar pedido"),
        "back_to_calendar": tr(
            lang,
            "Назад к календарю",
            "Back to calendar",
            "Voltar ao calendario",
        ),
        "chatbot_link": tr(lang, "AI-чат", "AI Chat", "Chat AI"),
        "menu_link": tr(lang, "В меню", "Menu", "Menu"),
        "save_button": tr(lang, "Сохранить", "Save", "Guardar"),
        "cancel_button": tr(lang, "Отмена", "Cancel", "Cancelar"),
        "language_label": tr(lang, "Язык", "Language", "Idioma"),
        "currency_label": tr(lang, "Валюта", "Currency", "Moeda"),
        "apply_button": tr(lang, "Применить", "Apply", "Aplicar"),
        "logout_button": tr(lang, "Выйти", "Logout", "Sair"),
    }
    return render(request, "order_form.html", context)
