# appointments/models.py
from django.db import models, transaction
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta, time, datetime, date

User = get_user_model()

class Service(models.Model):
    name = models.CharField(max_length=120)
    duration_minutes = models.PositiveIntegerField(default=30)  # service length
    price = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name} ({self.duration_minutes} min)"


class Veterinarian(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="veterinarian")
    bio = models.TextField(blank=True)
    services = models.ManyToManyField(Service, related_name="veterinarians", blank=True)

    class Meta:
        verbose_name = "Veterinarian"
        verbose_name_plural = "Veterinarians"

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class VetSchedule(models.Model):
    WEEK_DAYS = [(i, weekday) for i, weekday in enumerate(
        ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    )]

    vet = models.ForeignKey(Veterinarian, on_delete=models.CASCADE, related_name="schedules")
    week_day = models.IntegerField(choices=WEEK_DAYS)  # 0=Monday
    start_time = models.TimeField()
    end_time = models.TimeField()

    class Meta:
        unique_together = ("vet", "week_day", "start_time", "end_time")
        ordering = ("vet", "week_day", "start_time")

    def __str__(self):
        return f"{self.vet} - {self.get_week_day_display()} {self.start_time}-{self.end_time}"


class VetTimeOff(models.Model):
    vet = models.ForeignKey(Veterinarian, on_delete=models.CASCADE, related_name="timeoffs")
    start_datetime = models.DateTimeField()
    end_datetime = models.DateTimeField()
    reason = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ("-start_datetime",)

    def clean(self):
        if self.end_datetime <= self.start_datetime:
            raise ValidationError("End must be after start.")

    def __str__(self):
        return f"{self.vet} off {self.start_datetime} → {self.end_datetime}"


class Appointment(models.Model):
    STATUS_CHOICES = [
        ("pending","Pending"),
        ("confirmed","Confirmed"),
        ("cancelled","Cancelled"),
        ("completed","Completed"),
    ]

    pet = models.ForeignKey("pets.Pet", on_delete=models.CASCADE, related_name="appointments")
    client = models.ForeignKey("users.Client", on_delete=models.CASCADE, related_name="appointments")
    vet = models.ForeignKey(Veterinarian, on_delete=models.CASCADE, related_name="appointments")
    service = models.ForeignKey(Service, on_delete=models.PROTECT)
    start = models.DateTimeField()
    end = models.DateTimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-start",)
        indexes = [
            models.Index(fields=["vet", "start"]),
            models.Index(fields=["vet", "end"]),
            models.Index(fields=["client", "start"]),
        ]

    def clean(self):
        if self.end <= self.start:
            raise ValidationError("End must be after start.")
        if self.service and self.start and self.end:
            expected = self.start + timedelta(minutes=self.service.duration_minutes)
            # allow small tolerance (e.g. 1 minute)
            if abs((expected - self.end).total_seconds()) > 65:
                raise ValidationError("Appointment end doesn't match service duration.")

    def __str__(self):
        return f"{self.pet.name} with {self.vet} at {self.start:%Y-%m-%d %H:%M}"

    def overlaps(self):
        """
        Returns True if this appointment overlaps another confirmed/pending appointment for same vet.
        """
        qs = Appointment.objects.filter(vet=self.vet, status__in=["pending","confirmed"]) \
            .exclude(pk=self.pk) \
            .filter(start__lt=self.end, end__gt=self.start)
        return qs.exists()

    def save(self, *args, **kwargs):
        self.clean()
        # check conflicts inside transaction in view to avoid race. Save simple here.
        super().save(*args, **kwargs)


class MedicalRecord(models.Model):
    """Medical records created by veterinarians for appointments"""
    appointment = models.OneToOneField(
        Appointment,
        on_delete=models.CASCADE,
        related_name="medical_record"
    )
    vet = models.ForeignKey(Veterinarian, on_delete=models.CASCADE, related_name="medical_records")
    pet = models.ForeignKey("pets.Pet", on_delete=models.CASCADE, related_name="medical_records")
    diagnosis = models.TextField(help_text="Diagnosis and findings")
    treatment = models.TextField(help_text="Treatment provided")
    prescription = models.TextField(blank=True, help_text="Prescribed medications")
    notes = models.TextField(blank=True, help_text="Additional notes")
    follow_up_required = models.BooleanField(default=False)
    follow_up_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"Medical Record - {self.pet.name} - {self.appointment.start:%Y-%m-%d}"


class MedicalRecord(models.Model):
    """Medical records created by veterinarians for appointments"""
    appointment = models.OneToOneField(
        Appointment,
        on_delete=models.CASCADE,
        related_name="medical_record"
    )
    vet = models.ForeignKey(Veterinarian, on_delete=models.CASCADE, related_name="medical_records")
    pet = models.ForeignKey("pets.Pet", on_delete=models.CASCADE, related_name="medical_records")
    diagnosis = models.TextField(help_text="Diagnosis and findings")
    treatment = models.TextField(help_text="Treatment provided")
    prescription = models.TextField(blank=True, help_text="Prescribed medications")
    notes = models.TextField(blank=True, help_text="Additional notes")
    follow_up_required = models.BooleanField(default=False)
    follow_up_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"Medical Record - {self.pet.name} - {self.appointment.start:%Y-%m-%d}"