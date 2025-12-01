from django.contrib import admin
from .models import Service, Veterinarian, VetSchedule, Appointment

admin.site.register(Service)
admin.site.register(Veterinarian)
admin.site.register(VetSchedule)
admin.site.register(Appointment)
