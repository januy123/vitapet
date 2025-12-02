# appointments/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponseBadRequest
from django.template.loader import render_to_string
from django.db import transaction
from django.utils import timezone
from .models import Service, Veterinarian, Appointment
from pets.models import Pet
from users.models import Client
from .utils import get_vet_daily_slots
from datetime import datetime
from django.views.decorators.http import require_POST

@login_required
def booking_start(request):
    """ Page: pick pet, service, (optionally vet) """
    client = getattr(request.user, "client", None)
    if not client:
        return redirect("home")
    pets = Pet.objects.filter(owner=client)
    services = Service.objects.filter(active=True)
    vets = Veterinarian.objects.all()
    return render(request, "appointments/booking_start.html", {"pets": pets, "services": services, "vets": vets})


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
        return JsonResponse({"error": "missing params"}, status=400)

    vet = get_object_or_404(Veterinarian, id=vet_id)
    service = get_object_or_404(Service, id=service_id)
    try:
        target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        return JsonResponse({"error": "invalid date"}, status=400)

    slots = get_vet_daily_slots(vet, target_date, service.duration_minutes)
    # prepare simple serializable data
    slots_serial = [{"start": s.isoformat(), "end": e.isoformat(), "label": s.strftime("%I:%M %p")} for s,e in slots]
    html = render_to_string("appointments/_slots.html", {"slots": slots_serial})
    return JsonResponse({"html": html, "slots": slots_serial})


@login_required
def book_slot(request):
    """
    POST booking. Expects: pet_id, vet_id, service_id, start (ISO)
    We'll use DB transaction + re-check overlap to avoid race.
    """
    if request.method != "POST":
        return HttpResponseBadRequest("POST only")

    pet_id = request.POST.get("pet_id")
    vet_id = request.POST.get("vet_id")
    service_id = request.POST.get("service_id")
    start_iso = request.POST.get("start")

    if not all([pet_id, vet_id, service_id, start_iso]):
        return JsonResponse({"success": False, "error": "missing parameters"}, status=400)

    # 🔥 FIX HERE — use pet_id instead of id
    pet = get_object_or_404(Pet, pet_id=pet_id)

    # Vet at Service okay dahil default primary key = id
    vet = get_object_or_404(Veterinarian, id=vet_id)
    service = get_object_or_404(Service, id=service_id)

    start_dt = datetime.fromisoformat(start_iso)
    if start_dt.tzinfo is None:
        # assume current timezone
        start_dt = timezone.make_aware(start_dt)

    end_dt = start_dt + timezone.timedelta(minutes=service.duration_minutes)

    # Validate pet owner
    if pet.owner.user != request.user:
        return JsonResponse({"success": False, "error": "unauthorized pet"}, status=403)

    # Transaction for locking
    with transaction.atomic():
        overlapping = Appointment.objects.select_for_update().filter(
            vet=vet,
            status__in=["pending", "confirmed"],
            start__lt=end_dt,
            end__gt=start_dt
        )
        if overlapping.exists():
            return JsonResponse({"success": False, "error": "slot already taken"}, status=409)

        ap = Appointment.objects.create(
            pet=pet,
            client=pet.owner,
            vet=vet,
            service=service,
            start=start_dt,
            end=end_dt,
            status="confirmed"
        )

    html = render_to_string("appointments/_appointment_row.html", {"appt": ap})
    return JsonResponse({"success": True, "html": html, "appointment_id": ap.id})


def appointment_home(request):
    return render(request, "appointments/home.html")


@login_required
def my_appointments(request):
    client = request.user.client  # client model
    appointments = Appointment.objects.filter(client=client).order_by('-start')

    return render(request, "appointments/my_appointments.html", {
        "appointments": appointments
    })

@login_required
@require_POST
def cancel_appointment(request, appt_id):

    try:
        appt = Appointment.objects.get(id=appt_id, client=request.user.client)
    except Appointment.DoesNotExist:
        return JsonResponse({"success": False, "error": "Appointment not found."})

    # Prevent recancel
    if appt.status == "cancelled":
        return JsonResponse({"success": False, "error": "Already cancelled."})

    # Update the status
    appt.status = "cancelled"
    appt.save()

    return JsonResponse({"success": True})
