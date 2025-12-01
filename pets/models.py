from django.db import models
from django.conf import settings
from users.models import Client  # make sure Client model exists in users app

class Pet(models.Model):
    SPECIES_CHOICES = [
        ('Dog', 'Dog'),
        ('Cat', 'Cat'),
        ('Bird', 'Bird'),
        ('Other', 'Other'),
    ]

    GENDER_CHOICES = [
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Unknown', 'Unknown'),
    ]

    pet_id = models.AutoField(primary_key=True)
    owner = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='pets')
    name = models.CharField(max_length=120)
    species = models.CharField(max_length=30, choices=SPECIES_CHOICES, default='Dog')
    breed = models.CharField(max_length=120, blank=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, default='Unknown')
    birthdate = models.DateField(null=True, blank=True)
    photo = models.ImageField(upload_to='pet_photos/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.owner.user.username})"
