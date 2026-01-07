from django.db import models
from django.core.validators import FileExtensionValidator
from django.urls import reverse
import os

class Filiere(models.Model):
    nom = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    date_creation = models.DateField(auto_now_add=True)

    def __str__(self):
        return self.nom

    class Meta:
        verbose_name = "Filière"
        verbose_name_plural = "Filières"

class Annee(models.Model):
    titre = models.CharField(max_length=20, help_text="Ex: 2024-2025")
    
    def __str__(self):
        return self.titre

    class Meta:
        verbose_name = "Année Scolaire"
        verbose_name_plural = "Années Scolaires"
        ordering = ['-titre']

class Enseignant(models.Model):
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    specialite = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f"{self.nom} {self.prenom}"

    class Meta:
        verbose_name = "Enseignant"
        verbose_name_plural = "Enseignants"

class Module(models.Model):
    nom = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    filiere = models.ForeignKey(Filiere, on_delete=models.CASCADE, related_name='modules')
    coefficient = models.IntegerField(default=1)

    def __str__(self):
        return f"{self.nom} ({self.filiere.nom})"

    class Meta:
        verbose_name = "Module"
        verbose_name_plural = "Modules"

class Categorie(models.Model):
    nom = models.CharField(max_length=50)
    # Ex: Cours, TD, TP, Examens, Résumés
    
    def __str__(self):
        return self.nom

    class Meta:
        verbose_name = "Catégorie"
        verbose_name_plural = "Catégories"

class Document(models.Model):
    titre = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    fichier_pdf = models.FileField(
        upload_to='documents/pdfs/%Y/%m/%d/',
        validators=[FileExtensionValidator(allowed_extensions=['pdf'])]
    )
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name='documents')
    enseignant = models.ForeignKey(Enseignant, on_delete=models.SET_NULL, null=True, blank=True, related_name='documents')
    annee = models.ForeignKey(Annee, on_delete=models.SET_NULL, null=True, blank=True, related_name='documents')
    categorie = models.ForeignKey(Categorie, on_delete=models.SET_NULL, null=True, blank=True, related_name='documents')
    
    date_upload = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    nombre_vues = models.PositiveIntegerField(default=0)
    taille_fichier = models.PositiveIntegerField(default=0, help_text="Taille en octets")
    nombre_pages = models.PositiveIntegerField(default=0)
    est_public = models.BooleanField(default=True)
    mots_cles = models.CharField(max_length=500, blank=True, help_text="Mots-clés séparés par des virgules")
    upload_par = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True, related_name='documents_uploades')

    def __str__(self):
        return self.titre

    def save(self, *args, **kwargs):
        if self.fichier_pdf:
            try:
                self.taille_fichier = self.fichier_pdf.size
            except Exception:
                pass
        super().save(*args, **kwargs)

    @property
    def taille_formattee(self):
        if self.taille_fichier < 1024:
            return f"{self.taille_fichier} o"
        elif self.taille_fichier < 1048576:
            return f"{self.taille_fichier / 1024:.1f} KB"
        else:
            return f"{self.taille_fichier / 1048576:.1f} MB"

    @property
    def extension(self):
        return os.path.splitext(self.fichier_pdf.name)[1].lower()

    def get_absolute_url(self):
        return reverse('documents:document_detail', kwargs={'pk': self.pk})

    class Meta:
        verbose_name = "Document PDF"
        verbose_name_plural = "Documents PDF"
        ordering = ['-date_upload']
        indexes = [
            models.Index(fields=['-date_upload']),
            models.Index(fields=['module']),
            models.Index(fields=['categorie']),
        ]

class Telechargement(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='telechargements')
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.TextField(blank=True)
    date_telechargement = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Téléchargement de {self.document.titre} le {self.date_telechargement:%Y-%m-%d %H:%M}"

    class Meta:
        ordering = ['-date_telechargement']
        verbose_name = "Téléchargement"
        verbose_name_plural = "Téléchargements"

class Consultation(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='consultations')
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.TextField(blank=True)
    date_consultation = models.DateTimeField(auto_now_add=True)
    duree = models.PositiveIntegerField(default=0, help_text="Durée en secondes")

    class Meta:
        ordering = ['-date_consultation']
        verbose_name = "Consultation"
        verbose_name_plural = "Consultations"
