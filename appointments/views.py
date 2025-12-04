# appointments/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponseBadRequest
from django.template.loader import render_to_string
from django.db import transaction
from django.utils import timezone
from django.contrib import messages
from .models import Service, Veterinarian, Appointment
from pets.models import Pet
from users.models import Client
from .utils import get_vet_daily_slots
from datetime import datetime
from decimal import Decimal

@login_required
def booking_start(request):
    """ Page: pick pet, service, (optionally vet) """
    client = getattr(request.user, "client", None)
    if not client:
        messages.error(request, "Client profile not found.")
        return redirect("home")
    
    pets = Pet.objects.filter(owner=client)
    if not pets.exists():
        messages.warning(request, "Please add a pet first before booking an appointment.")
        return redirect("pets:pet_list")  # Assuming you have a pet list URL
    
    services = Service.objects.filter(active=True)
    if not services.exists():
        messages.warning(request, "No services available at the moment.")
    
    vets = Veterinarian.objects.all()
    return render(request, "appointments/booking_start.html", {
        "pets": pets, 
        "services": services, 
        "vets": vets
    })


@login_required
def fetch_vets_for_service(request):
    """ AJAX: given service_id -> returns vets offering that service """
    service_id = request.GET.get("service_id")
    if not service_id:
        return JsonResponse({"error": "service_id required"}, status=400)
    vets = Veterinarian.objects.filter(services__id=service_id).distinct()
    html = render_to_string("appointments/_vet_options.html", {"vets": vets})
    return JsonResponse({"html": html})


@login_required
def fetch_slots(request):
    """
    AJAX: get available slots for a vet & date & service
    params: vet_id, date (YYYY-MM-DD), service_id
    returns: html rows or JSON data
    """
    vet_id = request.GET.get("vet_id")
    date_str = request.GET.get("date")
    service_id = request.GET.get("service_id")
    
    if not (vet_id and date_str and service_id):
        return JsonResponse({"error": "Missing required parameters."}, status=400)

    try:
        vet = get_object_or_404(Veterinarian, id=vet_id)
        service = get_object_or_404(Service, id=service_id)
        target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        
        # Validate date is not in the past
        today = timezone.now().date()
        if target_date < today:
            return JsonResponse({"error": "Cannot select past dates."}, status=400)
            
    except ValueError:
        return JsonResponse({"error": "Invalid date format."}, status=400)
    except Exception as e:
        return JsonResponse({"error": "An error occurred. Please try again."}, status=500)

    try:
        slots = get_vet_daily_slots(vet, target_date, service.duration_minutes)
        # prepare simple serializable data
        slots_serial = [{"start": s.isoformat(), "end": e.isoformat(), "label": s.strftime("%I:%M %p")} for s,e in slots]
        html = render_to_string("appointments/_slots.html", {"slots": slots_serial})
        return JsonResponse({"html": html, "slots": slots_serial})
    except Exception as e:
        return JsonResponse({"error": "Error calculating available slots."}, status=500)


@login_required
def book_slot(request):
    """
    POST booking. Expects: pet_id, vet_id, service_id, start (ISO), notes (optional),
    payment_method, reference_number, proof_of_payment (optional file)
    We'll use DB transaction + re-check overlap to avoid race.
    Auto-creates invoice and payment record.
    """
    if request.method != "POST":
        return HttpResponseBadRequest("POST only")

    pet_id = request.POST.get("pet_id")
    vet_id = request.POST.get("vet_id")
    service_id = request.POST.get("service_id")
    start_iso = request.POST.get("start")
    notes = request.POST.get("notes", "").strip()
    payment_method = request.POST.get("payment_method")
    reference_number = request.POST.get("reference_number", "").strip()
    proof_file = request.FILES.get("proof_of_payment")

    if not all([pet_id, vet_id, service_id, start_iso, payment_method]):
        return JsonResponse({"success": False, "error": "Please fill in all required fields including payment method."}, status=400)

    try:
        pet = get_object_or_404(Pet, pet_id=pet_id)
        vet = get_object_or_404(Veterinarian, id=vet_id)
        service = get_object_or_404(Service, id=service_id)
    except Exception as e:
        return JsonResponse({"success": False, "error": "Invalid selection. Please try again."}, status=400)

    # Validate pet owner
    if pet.owner.user != request.user:
        return JsonResponse({"success": False, "error": "You can only book appointments for your own pets."}, status=403)

    # Parse datetime
    try:
        start_dt = datetime.fromisoformat(start_iso.replace('Z', '+00:00'))
        if start_dt.tzinfo is None:
            start_dt = timezone.make_aware(start_dt)
    except (ValueError, AttributeError):
        return JsonResponse({"success": False, "error": "Invalid date/time format."}, status=400)

    # Validate date is not in the past
    if start_dt < timezone.now():
        return JsonResponse({"success": False, "error": "Cannot book appointments in the past."}, status=400)

    end_dt = start_dt + timezone.timedelta(minutes=service.duration_minutes)

    # Transaction for locking
    try:
        with transaction.atomic():
            overlapping = Appointment.objects.select_for_update().filter(
                vet=vet,
                status__in=["pending", "confirmed"],
                start__lt=end_dt,
                end__gt=start_dt
            )
            if overlapping.exists():
                return JsonResponse({
                    "success": False, 
                    "error": "This time slot is no longer available. Please select another time."
                }, status=409)

            # Create appointment
            ap = Appointment.objects.create(
                pet=pet,
                client=pet.owner,
                vet=vet,
                service=service,
                start=start_dt,
                end=end_dt,
                status="pending",
                notes=notes
            )

            # Auto-create invoice
            from billing.models import Invoice, Payment
            
            invoice = Invoice.objects.create(
                appointment=ap,
                client=pet.owner,
                service=service,
                amount=service.price or Decimal("0.00"),
                status="pending",
                notes=f"Auto-generated for appointment on {start_dt.strftime('%B %d, %Y at %I:%M %p')}"
            )

            # Create payment record
            payment = Payment.objects.create(
                invoice=invoice,
                amount=service.price or Decimal("0.00"),
                method=payment_method,
                status="pending",
                reference=reference_number,
                proof_of_payment=proof_file
            )

    except Exception as e:
        return JsonResponse({"success": False, "error": f"An error occurred while booking: {str(e)}"}, status=500)

    html = render_to_string("appointments/_appointment_row.html", {"appt": ap})
    return JsonResponse({
        "success": True, 
        "html": html, 
        "appointment_id": ap.id,
        "invoice_no": invoice.invoice_no,
        "message": f"Appointment booked successfully for {pet.name} on {start_dt.strftime('%B %d, %Y at %I:%M %p')}. Invoice {invoice.invoice_no} created. Payment pending verification."
    })


def appointment_home(request):
    """Redirect to booking start or client dashboard"""
    if request.user.is_authenticated:
        client = getattr(request.user, "client", None)
        if client:
            return redirect("appointments:booking_start")
    return redirect("home")


@login_required
def my_appointments(request):
    client = getattr(request.user, "client", None)
    if not client:
        messages.error(request, "Client profile not found.")
        return redirect("home")
    
    appointments = Appointment.objects.filter(client=client).select_related(
        'pet', 'service', 'vet__user'
    ).prefetch_related('invoice__payments').order_by('-start')

    return render(request, "appointments/my_appointments.html", {
        "appointments": appointments
    })