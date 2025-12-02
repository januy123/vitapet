from django.urls import path
from . import views

app_name = 'appointments'

urlpatterns = [
    path('book/', views.booking_start, name='booking_start'),
    path('ajax/vets-for-service/', views.fetch_vets_for_service, name='fetch_vets_for_service'),
    path('ajax/fetch-slots/', views.fetch_slots, name='fetch_slots'),
    path('ajax/book-slot/', views.book_slot, name='book_slot'),
    path('', views.appointment_home, name='appointment_home'),

    path("my/", views.my_appointments, name="my_appointments"),

    path('ajax/cancel/<int:appt_id>/', views.cancel_appointment, name='cancel_appointment'),

]
