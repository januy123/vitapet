from django.contrib import admin
from .models import Invoice, Payment


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ("invoice_no", "client", "service", "amount", "status", "created_at")
    list_filter = ("status", "service")
    search_fields = ("invoice_no", "client__user__username")


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("invoice", "amount", "method", "status", "received_at")
    list_filter = ("method", "status")
    search_fields = ("invoice__invoice_no", "reference")
