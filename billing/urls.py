from django.urls import path
from . import views

app_name = "billing"

urlpatterns = [
    # Staff routes
    path("staff/", views.staff_dashboard, name="staff_dashboard"),
    path("staff/invoice/", views.create_invoice, name="create_invoice"),
    path("staff/payment/", views.record_payment, name="record_payment"),
    path("staff/invoice/<int:invoice_id>/", views.invoice_detail, name="invoice_detail"),
    path("staff/invoice/<int:invoice_id>/status/", views.update_invoice_status, name="update_invoice_status"),
    
    # Client routes
    path("my-invoices/", views.client_invoices, name="client_invoices"),
    path("my-invoices/<int:invoice_id>/", views.client_invoice_detail, name="client_invoice_detail"),
]

