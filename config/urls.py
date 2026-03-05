from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

from cake_orders.views import (
    calendar_view,
    chatbot_view,
    dashboard,
    main_menu,
    order_create,
    order_edit,
    signup_view,
)

admin.site.site_header = "Cakefy Admin"
admin.site.site_title = "Cakefy Admin"
admin.site.index_title = "Cakefy Management"

urlpatterns = [
    path('admin/', admin.site.urls),
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('signup/', signup_view, name='signup'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('', main_menu, name='main_menu'),
    path('dashboard/', dashboard, name='dashboard'),
    path('calendar/', calendar_view, name='calendar'),
    path('chatbot/', chatbot_view, name='chatbot'),
    path('orders/new/', order_create, name='order_create'),
    path('orders/<int:pk>/edit/', order_edit, name='order_edit'),
]
