from django import forms
from django.contrib.auth.models import User
from .models import Client


class RegisterForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput)
    confirm_password = forms.CharField(widget=forms.PasswordInput)
    contact_no = forms.CharField(max_length=20)
    address = forms.CharField(widget=forms.Textarea)

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'password']

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get('password')
        confirm = cleaned.get('confirm_password')

        if password != confirm:
            raise forms.ValidationError("Passwords do not match.")

        return cleaned


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']


class ClientProfileForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = ['contact_no', 'address', 'profile_picture']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
            'profile_picture': forms.FileInput(attrs={'accept': 'image/*'}),
        }
