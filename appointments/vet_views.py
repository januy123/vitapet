# Veterinarian Dashboard Views
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q
from datetime import datetime, date
from .models import Appointment, Veterinarian, MedicalRecord
from pets.models import Pet
from .forms import MedicalRecordForm


@login_required
def vet_dashboard(request):
    """Veterinarian Dashboard"""
    vet = getattr(request.user, "veterinarian", None)
    if not vet:
        messages.error(request, "Veterinarian profile not found.")
        return redirect("home")
    
    today = timezone.now().date()
    now = timezone.now()
    
    # Today's appointments
    today_appointments = Appointment.objects.filter(
        vet=vet,
        start__date=today
    ).select_related("pet", "client__user", "service").order_by("start")
    
    # Pending appointments (upcoming)
    pending_appointments = Appointment.objects.filter(
        vet=vet,
        status__in=["pending", "confirmed"],
        start__gte=now
    ).select_related("pet", "client__user", "service").order_by("start")[:10]
    
    # Recent medical records
    recent_records = MedicalRecord.objects.filter(
        vet=vet
    ).select_related("pet", "appointment").order_by("-created_at")[:5]
    
    context = {
        "vet": vet,
        "today_appointments": today_appointments,
        "pending_appointments": pending_appointments,
        "recent_records": recent_records,
        "today": today,
    }
    return render(request, "vet/dashboard.html", context)


@login_required
def vet_appointments(request):
    """All appointments for veterinarian"""
    vet = getattr(request.user, "veterinarian", None)
    if not vet:
        messages.error(request, "Veterinarian profile not found.")
        return redirect("home")
    
    status_filter = request.GET.get("status", "")
    appointments = Appointment.objects.filter(vet=vet).select_related(
        "pet", "client__user", "service"
    )
    
    if status_filter:
        appointments = appointments.filter(status=status_filter)
    
    appointments = appointments.order_by("-start")
    
    context = {
        "vet": vet,
        "appointments": appointments,
        "status_filter": status_filter,
    }
    return render(request, "vet/appointments.html", context)


@login_required
def vet_pet_history(request, pet_id):
    """Pet medical history for veterinarian"""
    vet = getattr(request.user, "veterinarian", None)
    if not vet:
        messages.error(request, "Veterinarian profile not found.")
        return redirect("home")
    
    pet = get_object_or_404(Pet, pet_id=pet_id)
    
    # Get all appointments for this pet with this vet
    appointments = Appointment.objects.filter(
        pet=pet,
        vet=vet
    ).select_related("service").order_by("-start")
    
    # Get medical records
    medical_records = MedicalRecord.objects.filter(
        pet=pet,
        vet=vet
    ).select_related("appointment").order_by("-created_at")
    
    context = {
        "vet": vet,
        "pet": pet,
        "appointments": appointments,
        "medical_records": medical_records,
    }
    return render(request, "vet/pet_history.html", context)


@login_required
def approve_appointment(request, appointment_id):
    """Approve/confirm an appointment"""
    vet = getattr(request.user, "veterinarian", None)
    if not vet:
        messages.error(request, "Veterinarian profile not found.")
        return redirect("home")
    
    appointment = get_object_or_404(Appointment, id=appointment_id, vet=vet)
    
    if appointment.status == "pending":
        appointment.status = "confirmed"
        appointment.save()
        messages.success(request, f"Appointment confirmed for {appointment.pet.name}.")
    else:
        messages.info(request, "Appointment is already confirmed or completed.")
    
    return redirect("appointments:vet_appointments")


@login_required
def conduct_appointment(request, appointment_id):
    """Conduct appointment - view details and create medical record"""
    vet = getattr(request.user, "veterinarian", None)
    if not vet:
        messages.error(request, "Veterinarian profile not found.")
        return redirect("home")
    
    appointment = get_object_or_404(Appointment, id=appointment_id, vet=vet)
    
    # Check if medical record already exists
    medical_record = getattr(appointment, "medical_record", None)
    
    if request.method == "POST":
        form = MedicalRecordForm(request.POST, instance=medical_record)
        if form.is_valid():
            record = form.save(commit=False)
            record.appointment = appointment
            record.vet = vet
            record.pet = appointment.pet
            record.save()
            
            # Mark appointment as completed
            appointment.status = "completed"
            appointment.save()
            
            messages.success(request, "Medical record created and appointment marked as completed.")
            return redirect("appointments:vet_appointments")
    else:
        form = MedicalRecordForm(instance=medical_record)
    
    context = {
        "vet": vet,
        "appointment": appointment,
        "form": form,
        "medical_record": medical_record,
    }
    return render(request, "vet/conduct_appointment.html", context)

