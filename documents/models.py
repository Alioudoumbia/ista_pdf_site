from django.db import models
from django.core.validators import FileExtensionValidator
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
    titre = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    fichier_pdf = models.FileField(
        upload_to='documents/%Y/%m/',
        validators=[FileExtensionValidator(allowed_extensions=['pdf'])]
    )
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name='documents')
    enseignant = models.ForeignKey(Enseignant, on_delete=models.SET_NULL, null=True, blank=True)
    annee = models.ForeignKey(Annee, on_delete=models.SET_NULL, null=True)
    categorie = models.ForeignKey(Categorie, on_delete=models.SET_NULL, null=True)
    
    date_upload = models.DateTimeField(auto_now_add=True)
    nombre_vues = models.PositiveIntegerField(default=0)
    taille_fichier = models.CharField(max_length=50, blank=True, editable=False)

    def __str__(self):
        return self.titre

    def save(self, *args, **kwargs):
        if self.fichier_pdf:
            # Calculate file size
            try:
                self.taille_fichier = f"{self.fichier_pdf.size / 1024 / 1024:.2f} MB"
            except:
                pass
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "Document PDF"
        verbose_name_plural = "Documents PDF"
        ordering = ['-date_upload']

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
