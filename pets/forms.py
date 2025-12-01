from django import forms
from .models import Pet

class PetForm(forms.ModelForm):
    birthdate = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}), required=False)

    class Meta:
        model = Pet
        fields = ['name', 'species', 'breed', 'gender', 'birthdate', 'photo']
