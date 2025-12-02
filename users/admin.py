from django.contrib import admin
from .models import Client, Staff


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ("user", "contact_no", "address")
    search_fields = ("user__username", "user__first_name", "user__last_name")


@admin.register(Staff)
class StaffAdmin(admin.ModelAdmin):
    list_display = ("user", "position", "contact_no", "created_at")
    search_fields = ("user__username", "user__first_name", "user__last_name", "position")
