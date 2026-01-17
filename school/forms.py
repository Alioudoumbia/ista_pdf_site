from django import forms
from django.contrib.auth.models import User
from documents.models import Profile

class UserUpdateForm(forms.ModelForm):
    email = forms.EmailField(label="Adresse Email")
    first_name = forms.CharField(label="Prénom")
    last_name = forms.CharField(label="Nom")

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name']

class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ['avatar', 'bio']
        labels = {
            'avatar': 'Photo de profil',
            'bio': 'Biographie / A propos',
        }

class LinkChildForm(forms.Form):
    last_name = forms.CharField(label="Nom de famille de l'enfant", max_length=100)
    date_of_birth = forms.DateField(label="Date de naissance", widget=forms.DateInput(attrs={'type': 'date'}))
