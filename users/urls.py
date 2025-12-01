from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.register_page, name='register'),
    path('login/', views.login_page, name='login'),
    path('dashboard/', views.client_dashboard, name='client_dashboard'),
    path('logout/', views.logout_page, name='logout'),
    


]
