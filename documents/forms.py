from django import forms
from django.core.exceptions import ValidationError
from .models import Document, CategorieDocument, Module, Filiere, Enseignant, AnneeScolaire
import os

class DocumentUploadForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = [
            'titre', 'description', 'fichier_pdf', 'module',
            'enseignant', 'annee_scolaire', 'categorie', 'mots_cles', 'est_public'
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'mots_cles': forms.TextInput(attrs={
                'placeholder': 'Ex: python, django, web, base de données'
            }),
        }
    
    def clean_fichier_pdf(self):
        fichier = self.cleaned_data.get('fichier_pdf')
        if fichier:
            ext = os.path.splitext(fichier.name)[1].lower()
            if ext != '.pdf':
                raise ValidationError("Seuls les fichiers PDF sont autorisés.")
            max_size = 10 * 1024 * 1024
            if fichier.size > max_size:
                raise ValidationError(f"La taille du fichier ne doit pas dépasser 10MB. Taille actuelle: {fichier.size / (1024*1024):.1f}MB")
        return fichier

class DocumentFilterForm(forms.Form):
    q = forms.CharField(
        required=False,
        label='Rechercher',
        widget=forms.TextInput(attrs={
            'placeholder': 'Rechercher par titre, description...',
            'class': 'w-full px-4 py-2 rounded-lg border border-gray-300 focus:border-blue-500 focus:ring-2 focus:ring-blue-200'
        })
    )
    
    filiere = forms.ModelChoiceField(
        queryset=Filiere.objects.all(),
        required=False,
        empty_label="Toutes les filières",
        label="Filière"
    )
    
    module = forms.ModelChoiceField(
        queryset=Module.objects.all(),
        required=False,
        empty_label="Tous les modules",
        label="Module"
    )
    
    categorie = forms.ModelChoiceField(
        queryset=CategorieDocument.objects.all(),
        required=False,
        empty_label="Toutes les catégories",
        label="Catégorie"
    )
    
    annee = forms.ModelChoiceField(
        queryset=AnneeScolaire.objects.all(),
        required=False,
        empty_label="Toutes les années",
        label="Année scolaire"
    )
    
    enseignant = forms.ModelChoiceField(
        queryset=Enseignant.objects.all(),
        required=False,
        empty_label="Tous les enseignants",
        label="Enseignant"
    )
    
    order_by = forms.ChoiceField(
        choices=[
            ('-date_upload', 'Plus récents'),
            ('date_upload', 'Plus anciens'),
            ('titre', 'Titre A-Z'),
            ('-titre', 'Titre Z-A'),
            ('-nombre_vues', 'Plus consultés'),
        ],
        required=False,
        initial='-date_upload',
        label="Trier par"
    )

class BatchUploadForm(forms.Form):
    fichier_pdf = forms.FileField(
        label="Fichiers PDF",
        widget=forms.ClearableFileInput(attrs={'multiple': True}),
        help_text="Sélectionnez plusieurs fichiers PDF à uploader"
    )
    
    module = forms.ModelChoiceField(
        queryset=Module.objects.all(),
        required=True,
        label="Module"
    )
    
    categorie = forms.ModelChoiceField(
        queryset=CategorieDocument.objects.all(),
        required=True,
        label="Catégorie par défaut"
    )
    
    def clean_fichier_pdf(self):
        fichiers = self.files.getlist('fichier_pdf')
        if not fichiers:
            raise ValidationError("Veuillez sélectionner au moins un fichier.")
        for fichier in fichiers:
            ext = os.path.splitext(fichier.name)[1].lower()
            if ext != '.pdf':
                raise ValidationError(f"Le fichier {fichier.name} n'est pas un PDF.")
            max_size = 10 * 1024 * 1024
            if fichier.size > max_size:
                raise ValidationError(f"Le fichier {fichier.name} dépasse 10MB.")
        return fichiers
