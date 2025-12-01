# appointments/forms.py
from django import forms
from .models import Appointment, Service, Veterinarian
from pets.models import Pet

class BookingStartForm(forms.Form):
    pet = forms.ModelChoiceField(queryset=Pet.objects.none())
    service = forms.ModelChoiceField(queryset=Service.objects.filter(active=True))
    vet = forms.ModelChoiceField(queryset=Veterinarian.objects.all(), required=False)

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user:
            client = getattr(user, "client", None)
            if client:
                self.fields["pet"].queryset = Pet.objects.filter(owner=client)
