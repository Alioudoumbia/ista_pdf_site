from django.core.management.base import BaseCommand
from documents.models import Filiere, AnneeScolaire, CategorieDocument, Enseignant, Module

class Command(BaseCommand):
    help = 'Importe les données initiales pour l\'application'
    
    def handle(self, *args, **kwargs):
        self.stdout.write('Importation des données initiales...')
        
        # Créer les filières
        filieres_data = [
            {'nom': 'Développement Digital', 'description': 'Formation en développement web et mobile'},
            {'nom': 'Infrastructure Digitale', 'description': 'Formation en réseaux et systèmes'},
            {'nom': 'Marketing Digital', 'description': 'Formation en marketing numérique'},
            {'nom': 'Data Science', 'description': 'Formation en analyse de données'},
        ]
        
        for data in filieres_data:
            filiere, created = Filiere.objects.get_or_create(
                nom=data['nom'],
                defaults=data
            )
            if created:
                self.stdout.write(f'Filière créée: {filiere.nom}')
        
        # Créer les années scolaires
        annees_data = [
            '2023-2024',
            '2024-2025',
            '2025-2026',
        ]
        
        for annee in annees_data:
            obj, created = AnneeScolaire.objects.get_or_create(annee=annee)
            if created:
                self.stdout.write(f'Année créée: {obj.annee}')
        
        # Créer les catégories
        categories_data = [
            {'nom': 'Cours', 'icone': 'fas fa-book'},
            {'nom': 'TD', 'icone': 'fas fa-pen'},
            {'nom': 'TP', 'icone': 'fas fa-laptop-code'},
            {'nom': 'Examens', 'icone': 'fas fa-file-alt'},
            {'nom': 'Résumés', 'icone': 'fas fa-sticky-note'},
        ]
        
        for data in categories_data:
            cat, created = CategorieDocument.objects.get_or_create(
                nom=data['nom'],
                defaults=data
            )
            if created:
                self.stdout.write(f'Catégorie créée: {cat.nom}')
        
        # Créer quelques enseignants
        enseignants_data = [
            {'nom': 'Alaoui', 'prenom': 'Karim', 'specialite': 'Développement Web', 'email': 'k.alaoui@ista.ma'},
            {'nom': 'Benjelloun', 'prenom': 'Fatima', 'specialite': 'Base de données', 'email': 'f.benjelloun@ista.ma'},
            {'nom': 'Mourad', 'prenom': 'Hassan', 'specialite': 'Réseaux', 'email': 'h.mourad@ista.ma'},
            {'nom': 'Zahir', 'prenom': 'Nadia', 'specialite': 'Marketing Digital', 'email': 'n.zahir@ista.ma'},
        ]
        
        for data in enseignants_data:
            enseignant, created = Enseignant.objects.get_or_create(
                email=data['email'],
                defaults=data
            )
            if created:
                self.stdout.write(f'Enseignant créé: {enseignant}')
        
        # Créer quelques modules (Ajout pour rendre l'app utilisable)
        try:
            dev_digital = Filiere.objects.get(nom='Développement Digital')
            infra_digital = Filiere.objects.get(nom='Infrastructure Digitale')
            
            modules_data = [
                {'code': 'M101', 'nom': 'Algorithmique', 'filiere': dev_digital, 'volume_horaire': 60, 'coefficient': 2},
                {'code': 'M102', 'nom': 'Python', 'filiere': dev_digital, 'volume_horaire': 80, 'coefficient': 3},
                {'code': 'M103', 'nom': 'Réseaux de base', 'filiere': infra_digital, 'volume_horaire': 70, 'coefficient': 2},
            ]
            
            for data in modules_data:
                module, created = Module.objects.get_or_create(
                    code=data['code'],
                    defaults=data
                )
                if created:
                    self.stdout.write(f'Module créé: {module.nom}')
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'Impossible de créer les modules: {e}'))

        self.stdout.write(self.style.SUCCESS('Importation des données terminée avec succès!'))
