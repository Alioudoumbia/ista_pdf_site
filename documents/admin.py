from django.contrib import admin 
from django.utils.html import format_html 
from django.urls import reverse 
from django.utils.text import Truncator 
from .models import ( 
    Document, Filiere, Module, Enseignant, 
    CategorieDocument, AnneeScolaire, Telechargement, Consultation 
) 

@admin.register(Filiere) 
class FiliereAdmin(admin.ModelAdmin): 
    list_display = ['nom', 'date_creation', 'document_count'] 
    search_fields = ['nom', 'description'] 
    list_filter = ['date_creation'] 
    
    def document_count(self, obj): 
        return obj.modules.aggregate(count=models.Count('documents'))['count'] 
    document_count.short_description = "Nombre de documents" 

@admin.register(AnneeScolaire) 
class AnneeScolaireAdmin(admin.ModelAdmin): 
    list_display = ['annee', 'date_debut', 'date_fin'] 
    ordering = ['-date_debut'] 
    search_fields = ['annee'] 

@admin.register(Enseignant) 
class EnseignantAdmin(admin.ModelAdmin): 
    list_display = ['nom', 'prenom', 'specialite', 'email', 'date_ajout'] 
    search_fields = ['nom', 'prenom', 'specialite', 'email'] 
    list_filter = ['date_ajout'] 

@admin.register(Module) 
class ModuleAdmin(admin.ModelAdmin): 
    list_display = ['code', 'nom', 'filiere', 'coefficient', 'volume_horaire'] 
    list_filter = ['filiere'] 
    search_fields = ['code', 'nom', 'description'] 
    autocomplete_fields = ['filiere'] 

@admin.register(CategorieDocument) 
class CategorieDocumentAdmin(admin.ModelAdmin): 
    list_display = ['nom', 'icone', 'document_count'] 
    search_fields = ['nom', 'description'] 
    
    def document_count(self, obj): 
        return obj.documents.count() 
    document_count.short_description = "Nombre de documents" 

@admin.register(Document) 
class DocumentAdmin(admin.ModelAdmin): 
    list_display = [ 
        'titre_truncated', 'module', 'categorie', 'enseignant', 
        'annee_scolaire', 'date_upload', 'nombre_vues', 'est_public' 
    ] 
    list_filter = [ 
        'est_public', 'categorie', 'module__filiere', 
        'annee_scolaire', 'date_upload' 
    ] 
    search_fields = ['titre', 'description', 'mots_cles'] 
    readonly_fields = [ 
        'date_upload', 'date_modification', 'nombre_vues', 
        'taille_fichier', 'nombre_pages', 'upload_par' 
    ] 
    autocomplete_fields = ['module', 'enseignant', 'annee_scolaire', 'categorie'] 
    fieldsets = ( 
        ('Informations principales', { 
            'fields': ('titre', 'description', 'mots_cles', 'est_public') 
        }), 
        ('Fichier PDF', { 
            'fields': ('fichier_pdf',) 
        }), 
        ('Classification', { 
            'fields': ('module', 'categorie', 'enseignant', 'annee_scolaire') 
        }), 
        ('Métadonnées', { 
            'fields': ( 
                'date_upload', 'date_modification', 'nombre_vues', 
                'taille_fichier', 'nombre_pages', 'upload_par' 
            ), 
            'classes': ('collapse',) 
        }), 
    ) 
    actions = ['make_public', 'make_private'] 
    
    def titre_truncated(self, obj): 
        return Truncator(obj.titre).chars(50) 
    titre_truncated.short_description = "Titre" 
    
    def make_public(self, request, queryset): 
        updated = queryset.update(est_public=True) 
        self.message_user(request, f"{updated} documents sont maintenant publics.") 
    make_public.short_description = "Rendre les documents publics" 
    
    def make_private(self, request, queryset): 
        updated = queryset.update(est_public=False) 
        self.message_user(request, f"{updated} documents sont maintenant privés.") 
    make_private.short_description = "Rendre les documents privés" 
    
    def save_model(self, request, obj, form, change): 
        if not change:  # Si c'est une création 
            obj.upload_par = request.user 
        super().save_model(request, obj, form, change) 

@admin.register(Telechargement) 
class TelechargementAdmin(admin.ModelAdmin): 
    list_display = ['document', 'ip_address', 'date_telechargement'] 
    list_filter = ['date_telechargement'] 
    search_fields = ['document__titre', 'ip_address'] 
    readonly_fields = ['document', 'ip_address', 'user_agent', 'date_telechargement'] 

@admin.register(Consultation) 
class ConsultationAdmin(admin.ModelAdmin): 
    list_display = ['document', 'ip_address', 'date_consultation', 'duree'] 
    list_filter = ['date_consultation'] 
    search_fields = ['document__titre', 'ip_address'] 
    readonly_fields = ['document', 'ip_address', 'user_agent', 'date_consultation', 'duree'] 

# Customisation de l'admin site 
admin.site.site_header = "ISTA TechnoLab - Administration des Documents" 
admin.site.site_title = "ISTA TechnoLab Admin" 
admin.site.index_title = "Bienvenue dans l'administration du site"
