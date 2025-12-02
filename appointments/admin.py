from django.contrib import admin
from .models import Service, Veterinarian, VetSchedule, VetTimeOff, Appointment, MedicalRecord


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("name", "duration_minutes", "price", "active")
    list_filter = ("active",)
    search_fields = ("name",)


@admin.register(Veterinarian)
class VeterinarianAdmin(admin.ModelAdmin):
    list_display = ("__str__", "user", "bio")
    search_fields = ("user__username", "user__first_name", "user__last_name")
    filter_horizontal = ("services",)


@admin.register(VetSchedule)
class VetScheduleAdmin(admin.ModelAdmin):
    list_display = ("vet", "week_day", "start_time", "end_time")
    list_filter = ("week_day", "vet")
    search_fields = ("vet__user__username",)


@admin.register(VetTimeOff)
class VetTimeOffAdmin(admin.ModelAdmin):
    list_display = ("vet", "start_datetime", "end_datetime", "reason")
    list_filter = ("vet", "start_datetime")
    search_fields = ("vet__user__username", "reason")


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("pet", "client", "vet", "service", "start", "status")
    list_filter = ("status", "start", "vet")
    search_fields = ("pet__name", "client__user__username", "vet__user__username")
    date_hierarchy = "start"


@admin.register(MedicalRecord)
class MedicalRecordAdmin(admin.ModelAdmin):
    list_display = ("pet", "vet", "appointment", "created_at", "follow_up_required")
    list_filter = ("follow_up_required", "created_at", "vet")
    search_fields = ("pet__name", "diagnosis", "treatment")
    date_hierarchy = "created_at"
