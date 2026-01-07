from django.contrib import admin
from django.utils.html import format_html
from .models import Filiere, Annee, Enseignant, Module, Categorie, Document

@admin.register(Filiere)
class FiliereAdmin(admin.ModelAdmin):
    list_display = ('nom', 'date_creation')
    search_fields = ('nom',)

@admin.register(Annee)
class AnneeAdmin(admin.ModelAdmin):
    list_display = ('titre',)

@admin.register(Enseignant)
class EnseignantAdmin(admin.ModelAdmin):
    list_display = ('nom', 'prenom', 'email', 'specialite')
    search_fields = ('nom', 'prenom', 'email')

@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ('nom', 'filiere', 'coefficient')
    list_filter = ('filiere',)
    search_fields = ('nom',)

@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display = ('nom',)

@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('titre', 'module', 'categorie', 'annee', 'taille_fichier', 'date_upload', 'preview_pdf')
    list_filter = ('annee', 'module__filiere', 'module', 'categorie', 'date_upload')
    search_fields = ('titre', 'description', 'module__nom')
    readonly_fields = ('taille_fichier', 'nombre_vues', 'preview_pdf_detail')
    date_hierarchy = 'date_upload'

    def preview_pdf(self, obj):
        if obj.fichier_pdf:
            return format_html('<a href="{}" target="_blank">Voir le PDF</a>', obj.fichier_pdf.url)
        return "-"
    preview_pdf.short_description = "Aperçu"

    def preview_pdf_detail(self, obj):
        if obj.fichier_pdf:
            return format_html('<iframe src="{}" width="100%" height="500px"></iframe>', obj.fichier_pdf.url)
        return "-"
    preview_pdf_detail.short_description = "Prévisualisation"
