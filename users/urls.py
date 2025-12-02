from django.urls import path
from . import views, admin_dashboard_views

urlpatterns = [
    path('register/', views.register_page, name='register'),
    path('login/', views.login_page, name='login'),
    path('dashboard/', views.client_dashboard, name='client_dashboard'),
    path('admin/dashboard/', admin_dashboard_views.admin_dashboard, name='admin_dashboard'),
    path('profile/', views.profile_view, name='profile'),
    path('logout/', views.logout_page, name='logout'),
]
