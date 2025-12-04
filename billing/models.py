from django.db import models
from django.utils import timezone
from decimal import Decimal
from django.core.validators import MinValueValidator


class Invoice(models.Model):
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("pending", "Pending Payment"),
        ("paid", "Paid"),
        ("void", "Void"),
    ]

    invoice_no = models.CharField(max_length=25, unique=True, editable=False)
    appointment = models.OneToOneField(
        "appointments.Appointment",
        on_delete=models.CASCADE,
        related_name="invoice",
    )
    client = models.ForeignKey(
        "users.Client",
        on_delete=models.CASCADE,
        related_name="invoices",
    )
    service = models.ForeignKey(
        "appointments.Service",
        on_delete=models.PROTECT,
        related_name="invoices",
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    issued_by = models.ForeignKey(
        "users.Staff",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invoices",
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return self.invoice_no

    def save(self, *args, **kwargs):
        if not self.invoice_no:
            timestamp = timezone.now().strftime("%Y%m%d%H%M%S")
            self.invoice_no = f"INV-{timestamp}"
        if not self.amount and self.service and self.service.price:
            self.amount = self.service.price
        super().save(*args, **kwargs)

    @property
    def total_paid(self):
        payments = self.payments.filter(status="completed").values_list("amount", flat=True)
        return sum(payments, Decimal("0.00"))

    @property
    def amount_due(self):
        return max(Decimal("0.00"), self.amount - self.total_paid)


class Payment(models.Model):
    METHOD_CHOICES = [
        ("gcash", "GCash"),
        ("paymaya", "PayMaya"),
        ("bank_transfer", "Bank Transfer"),
        ("card", "Credit/Debit Card"),
        ("cash", "Cash"),
    ]
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("completed", "Completed"),
        ("failed", "Failed"),
    ]

    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name="payments",
    )
    received_by = models.ForeignKey(
        "users.Staff",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payments",
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    method = models.CharField(max_length=20, choices=METHOD_CHOICES, default="gcash")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    reference = models.CharField(max_length=100, blank=True, help_text="Transaction/Reference Number")
    proof_of_payment = models.ImageField(
        upload_to='payment_proofs/',
        null=True,
        blank=True,
        help_text="Upload payment screenshot (optional)"
    )
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-received_at",)

    def __str__(self):
        return f"Payment {self.pk} - {self.invoice.invoice_no}"