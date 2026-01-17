from django.db import models
from django.urls import reverse
from django.core.files.base import ContentFile
import django.utils.timezone
import os
from .utils import extract_pdf_metadata, generate_pdf_thumbnail
from .validators import validate_pdf_file, validate_file_size

class Filiere(models.Model):
    nom = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    date_creation = models.DateField(auto_now_add=True)

    def __str__(self):
        return self.nom

    class Meta:
        verbose_name = "Filière"
        verbose_name_plural = "Filières"

class AnneeScolaire(models.Model):
    annee = models.CharField(max_length=20, help_text="Ex: 2024-2025")
    date_debut = models.DateField(default=django.utils.timezone.now)
    date_fin = models.DateField(default=django.utils.timezone.now)
    
    def __str__(self):
        return self.annee

    class Meta:
        verbose_name = "Année Scolaire"
        verbose_name_plural = "Années Scolaires"
        ordering = ['-annee']

class Enseignant(models.Model):
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    specialite = models.CharField(max_length=100, blank=True)
    date_ajout = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.nom} {self.prenom}"

    class Meta:
        verbose_name = "Enseignant"
        verbose_name_plural = "Enseignants"

class Module(models.Model):
    code = models.CharField(max_length=20, unique=True, default='MOD000')
    nom = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    filiere = models.ForeignKey(Filiere, on_delete=models.CASCADE, related_name='modules')
    coefficient = models.IntegerField(default=1)
    volume_horaire = models.PositiveIntegerField(default=0, help_text="Volume horaire en heures")

    def __str__(self):
        return f"{self.nom} ({self.filiere.nom})"

    class Meta:
        verbose_name = "Module"
        verbose_name_plural = "Modules"

class CategorieDocument(models.Model):
    nom = models.CharField(max_length=50)
    icone = models.CharField(max_length=50, blank=True, help_text="Classe FontAwesome (ex: fas fa-book)")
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
        validators=[validate_pdf_file, validate_file_size]
    )
    module = models.ForeignKey(Module, on_delete=models.CASCADE, null=True, blank=True, related_name='documents')
    enseignant = models.ForeignKey(Enseignant, on_delete=models.SET_NULL, null=True, blank=True, related_name='documents')
    annee_scolaire = models.ForeignKey(AnneeScolaire, on_delete=models.SET_NULL, null=True, blank=True, related_name='documents')
    categorie = models.ForeignKey(CategorieDocument, on_delete=models.SET_NULL, null=True, blank=True, related_name='documents')
    
    date_upload = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    nombre_vues = models.PositiveIntegerField(default=0)
    taille_fichier = models.PositiveIntegerField(default=0, help_text="Taille en octets")
    nombre_pages = models.PositiveIntegerField(default=0)
    image_apercu = models.ImageField(upload_to='documents/thumbnails/%Y/%m/%d/', blank=True, null=True)
    est_public = models.BooleanField(default=True)
    mots_cles = models.CharField(max_length=500, blank=True, help_text="Mots-clés séparés par des virgules")
    upload_par = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True, related_name='documents_uploades')

    def __str__(self):
        return self.titre

    def save(self, *args, **kwargs):
        # Update size
        if self.fichier_pdf:
            try:
                self.taille_fichier = self.fichier_pdf.size
            except Exception:
                pass

        # Call super save first to ensure file is saved to disk if it's a new upload
        # (This makes accessing .path safer for utils)
        # However, if we want to modify fields like nombre_pages, we should do it before?
        # If we do it after, we need to save again.
        
        # Strategy:
        # 1. If file is present and we can read it (e.g. UploadedFile), extract metadata before save.
        # 2. Thumbnail needs file to be readable.
        
        # Let's try to do it before super().save() if possible, or handle the path issue.
        # If self.fichier_pdf is an UploadedFile (in memory or temp), utils handle it.
        # If it's already saved, it has a path.
        
        if self.fichier_pdf:
            try:
                # Extract metadata
                if not self.nombre_pages:
                    metadata = extract_pdf_metadata(self.fichier_pdf)
                    if metadata.get('pages'):
                        self.nombre_pages = metadata['pages']
                    if not self.mots_cles and metadata.get('keywords'):
                        self.mots_cles = metadata['keywords'][:500]
            except Exception as e:
                print(f"Metadata extraction failed: {e}")

            try:
                # Generate thumbnail if missing
                if not self.image_apercu:
                    thumb_content = generate_pdf_thumbnail(self.fichier_pdf, output_path=None)
                    if thumb_content:
                        # Construct a filename for the thumbnail
                        pdf_name = os.path.basename(self.fichier_pdf.name)
                        thumb_name = os.path.splitext(pdf_name)[0] + '_thumb.png'
                        self.image_apercu.save(thumb_name, ContentFile(thumb_content), save=False)
            except Exception as e:
                print(f"Thumbnail generation failed: {e}")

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

class Profile(models.Model):
    user = models.OneToOneField('auth.User', on_delete=models.CASCADE, related_name='profile')
    avatar = models.ImageField(upload_to='profiles/avatars/', default='profiles/default_avatar.png', blank=True)
    bio = models.TextField(max_length=500, blank=True)
    filiere = models.ForeignKey(Filiere, on_delete=models.SET_NULL, null=True, blank=True)
    
    def __str__(self):
        return f'{self.user.username} Profile'
