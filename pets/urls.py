from django.urls import path
from . import views

app_name = 'pets'

urlpatterns = [
    path('', views.pet_list, name='pet_list'),
    path('add/', views.add_pet, name='add_pet'),
    path('edit/<int:pk>/', views.edit_pet, name='edit_pet'),
    path('detail/<int:pk>/', views.pet_detail, name='pet_detail'),
    path('delete/<int:pk>/', views.delete_pet, name='delete_pet'),
    path("<int:pk>/", views.pet_detail, name="pet_detail"),
]

