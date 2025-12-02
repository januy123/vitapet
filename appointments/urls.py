from django.urls import path
from . import views, vet_views

app_name = 'appointments'

urlpatterns = [
    path('book/', views.booking_start, name='booking_start'),
    path('ajax/vets-for-service/', views.fetch_vets_for_service, name='fetch_vets_for_service'),
    path('ajax/fetch-slots/', views.fetch_slots, name='fetch_slots'),
    path('ajax/book-slot/', views.book_slot, name='book_slot'),
    path('', views.appointment_home, name='appointment_home'),
    path("my/", views.my_appointments, name="my_appointments"),
    
    # Veterinarian routes
    path('vet/dashboard/', vet_views.vet_dashboard, name='vet_dashboard'),
    path('vet/appointments/', vet_views.vet_appointments, name='vet_appointments'),
    path('vet/appointments/<int:appointment_id>/approve/', vet_views.approve_appointment, name='approve_appointment'),
    path('vet/appointments/<int:appointment_id>/conduct/', vet_views.conduct_appointment, name='conduct_appointment'),
    path('vet/pet/<int:pet_id>/history/', vet_views.vet_pet_history, name='pet_history'),
]
