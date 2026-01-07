from django import forms
from .models import Document

class DocumentForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = ['titre', 'description', 'fichier_pdf', 'module', 'enseignant', 'annee', 'categorie']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }
