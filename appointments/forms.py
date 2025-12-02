# appointments/forms.py
from django import forms
from .models import Appointment, Service, Veterinarian, MedicalRecord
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


class MedicalRecordForm(forms.ModelForm):
    class Meta:
        model = MedicalRecord
        fields = ["diagnosis", "treatment", "prescription", "notes", "follow_up_required", "follow_up_date"]
        widgets = {
            "diagnosis": forms.Textarea(attrs={"rows": 4, "required": True}),
            "treatment": forms.Textarea(attrs={"rows": 4, "required": True}),
            "prescription": forms.Textarea(attrs={"rows": 3}),
            "notes": forms.Textarea(attrs={"rows": 3}),
            "follow_up_date": forms.DateInput(attrs={"type": "date"}),
        }
