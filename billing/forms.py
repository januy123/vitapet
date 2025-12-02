from django import forms
from appointments.models import Appointment
from .models import Invoice, Payment


class InvoiceCreateForm(forms.ModelForm):
    appointment = forms.ModelChoiceField(
        queryset=Appointment.objects.none(),
        help_text="Only appointments without invoices are listed.",
    )

    class Meta:
        model = Invoice
        fields = ["appointment", "amount", "notes"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        qs = Appointment.objects.filter(invoice__isnull=True).select_related(
            "pet", "client__user", "service"
        )
        self.fields["appointment"].queryset = qs
        self.fields["amount"].widget.attrs.update({"min": "0", "step": "0.01"})

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        appointment = self.cleaned_data.get("appointment")
        if appointment and amount <= 0:
            raise forms.ValidationError("Amount must be greater than zero.")
        return amount

    def save(self, staff=None, commit=True):
        invoice = super().save(commit=False)
        appointment = self.cleaned_data["appointment"]
        invoice.appointment = appointment
        invoice.client = appointment.client
        invoice.service = appointment.service
        if not invoice.amount:
            invoice.amount = appointment.service.price or 0
        # staff can be None for admin users without Staff profile
        invoice.issued_by = staff
        if commit:
            invoice.save()
        return invoice


class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ["invoice", "amount", "method", "reference"]
        widgets = {
            "amount": forms.NumberInput(attrs={"min": "0", "step": "0.01", "placeholder": "0.00"}),
            "method": forms.Select(attrs={"class": "form-control"}),
            "reference": forms.TextInput(attrs={"placeholder": "Optional: transaction reference"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only show invoices with outstanding balance
        self.fields["invoice"].queryset = Invoice.objects.exclude(
            status="void"
        ).exclude(status="paid").select_related("client__user", "service")
        
        # Format invoice choices to show useful info
        self.fields["invoice"].label_from_instance = lambda obj: (
            f"{obj.invoice_no} - {obj.client.user.get_full_name() or obj.client.user.username} "
            f"(₱{obj.amount_due} due)"
        )

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        invoice = self.cleaned_data.get("invoice")
        if amount <= 0:
            raise forms.ValidationError("Amount must be greater than zero.")
        if invoice and amount > invoice.amount_due:
            raise forms.ValidationError(
                f"Amount exceeds outstanding balance of ₱{invoice.amount_due}."
            )
        return amount

    def save(self, staff=None, commit=True):
        payment = super().save(commit=False)
        # staff can be None for admin users without Staff profile
        payment.received_by = staff
        payment.status = "completed"
        if commit:
            payment.save()
            invoice = payment.invoice
            if invoice.amount_due <= 0:
                invoice.status = "paid"
                invoice.save(update_fields=["status"])
        return payment

