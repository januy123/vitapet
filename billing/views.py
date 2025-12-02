from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render, get_object_or_404
from django.db.models import Sum, Q
from django.http import JsonResponse
from appointments.models import Appointment
from .models import Invoice, Payment
from .forms import InvoiceCreateForm, PaymentForm
from decimal import Decimal


def _require_staff_or_admin(request):
    """Check if user is staff (Staff model) or admin (is_superuser/is_staff)"""
    # Check if user is admin (Django superuser or staff flag)
    is_admin = request.user.is_authenticated and (request.user.is_superuser or request.user.is_staff)
    
    # Check if user has Staff profile
    staff = getattr(request.user, "staff", None)
    
    if not is_admin and staff is None:
        messages.error(request, "Staff or Admin access required.")
        return None, None
    
    return staff, is_admin


@login_required
def staff_dashboard(request):
    staff, is_admin = _require_staff_or_admin(request)
    if staff is None and not is_admin:
        return redirect("client_dashboard")

    # Get statistics
    total_invoices = Invoice.objects.count()
    pending_invoices = Invoice.objects.filter(status="pending").count()
    paid_invoices = Invoice.objects.filter(status="paid").count()
    total_revenue = Payment.objects.filter(status="completed").aggregate(
        total=Sum("amount")
    )["total"] or Decimal("0.00")

    # Get invoices with filters
    status_filter = request.GET.get("status", "")
    search_query = request.GET.get("search", "")
    
    invoices = Invoice.objects.select_related(
        "client__user", "service", "appointment", "issued_by"
    ).prefetch_related("payments")
    
    if status_filter:
        invoices = invoices.filter(status=status_filter)
    if search_query:
        invoices = invoices.filter(
            Q(invoice_no__icontains=search_query) |
            Q(client__user__username__icontains=search_query) |
            Q(client__user__first_name__icontains=search_query) |
            Q(client__user__last_name__icontains=search_query)
        )
    
    invoices = invoices.order_by("-created_at")[:50]  # Limit to recent 50
    
    # Get all appointments (not just pending for invoice)
    all_appointments = Appointment.objects.select_related(
        "pet", "client__user", "service", "vet"
    ).prefetch_related("invoice").order_by("-start")[:50]
    
    pending_appointments = Appointment.objects.filter(invoice__isnull=True).select_related(
        "pet", "client__user", "service", "vet"
    ).order_by("start")

    context = {
        "staff": staff,
        "is_admin": is_admin,
        "invoices": invoices,
        "pending_appointments": all_appointments,  # Show all appointments
        "invoice_form": InvoiceCreateForm(),
        "payment_form": PaymentForm(),
        "total_invoices": total_invoices,
        "pending_invoices": pending_invoices,
        "paid_invoices": paid_invoices,
        "total_revenue": total_revenue,
        "status_filter": status_filter,
        "search_query": search_query,
    }
    return render(request, "billing/staff_dashboard.html", context)


@login_required
def create_invoice(request):
    staff, is_admin = _require_staff_or_admin(request)
    if staff is None and not is_admin:
        return redirect("client_dashboard")

    if request.method != "POST":
        return redirect("billing:staff_dashboard")

    form = InvoiceCreateForm(request.POST)
    if form.is_valid():
        # For admin users without Staff profile, pass None (will be handled in form)
        invoice = form.save(staff=staff)
        messages.success(request, f"Invoice {invoice.invoice_no} created.")
    else:
        messages.error(request, "Please correct the errors below.")
    return redirect("billing:staff_dashboard")


@login_required
def record_payment(request):
    staff, is_admin = _require_staff_or_admin(request)
    if staff is None and not is_admin:
        return redirect("client_dashboard")

    if request.method != "POST":
        return redirect("billing:staff_dashboard")

    form = PaymentForm(request.POST)
    if form.is_valid():
        payment = form.save(staff=staff)
        invoice = payment.invoice
        messages.success(
            request,
            f"Payment of ₱{payment.amount} recorded for invoice {invoice.invoice_no}. "
            f"Remaining balance: ₱{invoice.amount_due}",
        )
    else:
        error_msg = "Could not record payment. "
        if form.errors:
            error_msg += " ".join([str(err) for err_list in form.errors.values() for err in err_list])
        messages.error(request, error_msg)
    return redirect("billing:staff_dashboard")


@login_required
def invoice_detail(request, invoice_id):
    """View invoice details with payment history"""
    staff, is_admin = _require_staff_or_admin(request)
    if staff is None and not is_admin:
        return redirect("client_dashboard")
    
    invoice = get_object_or_404(
        Invoice.objects.select_related("client__user", "service", "appointment__pet", "appointment__vet", "issued_by")
        .prefetch_related("payments__received_by"),
        id=invoice_id
    )
    
    payments = invoice.payments.all().order_by("-received_at")
    
    context = {
        "invoice": invoice,
        "payments": payments,
        "staff": staff,
        "is_admin": is_admin,
    }
    return render(request, "billing/invoice_detail.html", context)


@login_required
def update_invoice_status(request, invoice_id):
    """Update invoice status (void, mark as paid, etc.)"""
    staff, is_admin = _require_staff_or_admin(request)
    if staff is None and not is_admin:
        return JsonResponse({"success": False, "error": "Unauthorized"}, status=403)
    
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "POST required"}, status=400)
    
    invoice = get_object_or_404(Invoice, id=invoice_id)
    new_status = request.POST.get("status")
    
    if new_status not in dict(Invoice.STATUS_CHOICES):
        return JsonResponse({"success": False, "error": "Invalid status"}, status=400)
    
    invoice.status = new_status
    invoice.save()
    
    messages.success(request, f"Invoice {invoice.invoice_no} status updated to {invoice.get_status_display()}.")
    return JsonResponse({"success": True, "status": invoice.status, "status_display": invoice.get_status_display()})


@login_required
def client_invoices(request):
    """Client-facing view of their invoices and payments"""
    client = getattr(request.user, "client", None)
    staff, is_admin = _require_staff_or_admin(request)
    
    # If user is staff/admin, they can see all invoices
    # If user is regular client, they can only see their own
    if is_admin or staff:
        # Staff/admin can see all invoices
        invoices = Invoice.objects.select_related(
            "service", "appointment__pet", "appointment__vet", "client__user"
        ).prefetch_related("payments").order_by("-created_at")
    elif client:
        # Regular client can only see their own invoices
        invoices = Invoice.objects.filter(client=client).select_related(
            "service", "appointment__pet", "appointment__vet"
        ).prefetch_related("payments").order_by("-created_at")
    else:
        messages.error(request, "Client profile not found.")
        return redirect("client_dashboard")
    
    # Statistics
    total_invoices = invoices.count()
    pending_invoices = invoices.filter(status="pending").count()
    paid_invoices = invoices.filter(status="paid").count()
    total_owed = sum([inv.amount_due for inv in invoices if inv.status != "paid"])
    
    context = {
        "invoices": invoices,
        "total_invoices": total_invoices,
        "pending_invoices": pending_invoices,
        "paid_invoices": paid_invoices,
        "total_owed": total_owed,
        "is_admin": is_admin,
        "staff": staff,
        "is_client_view": not (is_admin or staff),  # Flag to show if this is client's own view
    }
    return render(request, "billing/client_invoices.html", context)


@login_required
def client_invoice_detail(request, invoice_id):
    """Client view of a specific invoice"""
    client = getattr(request.user, "client", None)
    staff, is_admin = _require_staff_or_admin(request)
    
    # If user is staff/admin, they can view any invoice
    # If user is regular client, they can only view their own
    if is_admin or staff:
        invoice = get_object_or_404(
            Invoice.objects.select_related("service", "appointment__pet", "appointment__vet", "client__user")
            .prefetch_related("payments"),
            id=invoice_id
        )
    elif client:
        invoice = get_object_or_404(
            Invoice.objects.select_related("service", "appointment__pet", "appointment__vet")
            .prefetch_related("payments"),
            id=invoice_id,
            client=client  # Ensure client can only see their own invoices
        )
    else:
        messages.error(request, "Client profile not found.")
        return redirect("client_dashboard")
    
    payments = invoice.payments.all().order_by("-received_at")
    
    context = {
        "invoice": invoice,
        "payments": payments,
        "is_admin": is_admin,
        "staff": staff,
        "is_client_view": not (is_admin or staff),  # Flag to show if this is client's own view
    }
    return render(request, "billing/client_invoice_detail.html", context)
