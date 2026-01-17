from django import forms 
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Document, Profile
from school.models import School
from django.core.exceptions import ValidationError 
import os 

class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=False, label="Adresse email")
    first_name = forms.CharField(max_length=100, required=False, label="Prénom")
    last_name = forms.CharField(max_length=100, required=False, label="Nom")
    school = forms.ModelChoiceField(queryset=School.objects.all(), required=True, label="École", empty_label="Sélectionnez votre école")

    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name')

    def __init__(self, *args, **kwargs):
        super(SignUpForm, self).__init__(*args, **kwargs)
        for field in self.fields:
            self.fields[field].help_text = None
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        if commit:
            user.save()
            # Handle UserProfile creation in view or here if possible
            # But better in view to keep form simple or here if we import UserProfile
        return user

class UserUpdateForm(forms.ModelForm):
    email = forms.EmailField()

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name']

class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ['avatar', 'bio', 'filiere']
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 3}),
        }

class DocumentUploadForm(forms.ModelForm): 
    class Meta: 
        model = Document 
        fields = ['titre', 'description', 'fichier_pdf', 'module', 
                 'enseignant', 'annee_scolaire', 'categorie'] 
        widgets = { 
            'description': forms.Textarea(attrs={'rows': 4}), 
            'fichier_pdf': forms.FileInput(attrs={'accept': '.pdf'}), 
        } 
 
class SearchForm(forms.Form): 
    q = forms.CharField( 
        required=False, 
        label='Rechercher', 
        widget=forms.TextInput(attrs={ 
            'placeholder': 'Rechercher un document...', 
            'class': 'search-input' 
        }) 
    ) 
    
    filiere = forms.ChoiceField( 
        required=False, 
        label='Filière' 
    ) 
    
    annee = forms.ChoiceField( 
        required=False, 
        label='Année' 
    ) 
    
    categorie = forms.ChoiceField( 
        required=False, 
        label='Catégorie' 
    ) 
    
    def __init__(self, *args, **kwargs): 
        super().__init__(*args, **kwargs) 
        # Les choix seront dynamiquement remplis dans la vue
