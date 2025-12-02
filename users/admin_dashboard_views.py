# Admin Dashboard Views
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Sum, Q
from django.utils import timezone
from datetime import datetime, timedelta
from django.contrib.auth.models import User
from appointments.models import Appointment, Service, Veterinarian, MedicalRecord
from pets.models import Pet
from users.models import Client, Staff
from billing.models import Invoice, Payment
from decimal import Decimal


@login_required
def admin_dashboard(request):
    """Admin Dashboard - Full system access"""
    if not (request.user.is_superuser or request.user.is_staff):
        messages.error(request, "Admin access required.")
        return redirect("client_dashboard")
    
    # Statistics
    today = timezone.now().date()
    
    # Counts
    total_clients = Client.objects.count()
    total_pets = Pet.objects.count()
    total_appointments_today = Appointment.objects.filter(start__date=today).count()
    total_veterinarians = Veterinarian.objects.count()
    total_staff = Staff.objects.count()
    total_services = Service.objects.count()
    
    # Earnings
    total_earnings = Payment.objects.filter(status="completed").aggregate(
        total=Sum("amount")
    )["total"] or Decimal("0.00")
    
    # Recent activity
    recent_appointments = Appointment.objects.select_related(
        "pet", "client__user", "vet__user", "service"
    ).order_by("-created_at")[:10]
    
    pending_appointments = Appointment.objects.filter(status="pending").count()
    confirmed_appointments = Appointment.objects.filter(status="confirmed").count()
    
    # Billing stats
    pending_invoices = Invoice.objects.filter(status="pending").count()
    paid_invoices = Invoice.objects.filter(status="paid").count()
    total_revenue = Payment.objects.filter(status="completed").aggregate(
        total=Sum("amount")
    )["total"] or Decimal("0.00")
    
    context = {
        "total_clients": total_clients,
        "total_pets": total_pets,
        "total_appointments_today": total_appointments_today,
        "total_veterinarians": total_veterinarians,
        "total_staff": total_staff,
        "total_services": total_services,
        "total_earnings": total_earnings,
        "recent_appointments": recent_appointments,
        "pending_appointments": pending_appointments,
        "confirmed_appointments": confirmed_appointments,
        "pending_invoices": pending_invoices,
        "paid_invoices": paid_invoices,
        "total_revenue": total_revenue,
    }
    return render(request, "admin/dashboard.html", context)

