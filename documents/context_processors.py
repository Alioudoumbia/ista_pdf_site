from .models import Filiere, AnneeScolaire, CategorieDocument
from school.models import Student
from django.utils import timezone

def site_info(request): 
    """Context processor pour les informations globales du site"""
    context = { 
        'site_name': 'Mon Ecole', 
        'site_description': 'Plateforme de gestion scolaire', 
        'total_filieres': Filiere.objects.count(), 
        'total_annees': AnneeScolaire.objects.count(), 
        'total_students': Student.objects.count(),
        'all_categories': CategorieDocument.objects.all(), 
        'current_year': timezone.now().year,
    }
    
    if request.user.is_authenticated:
        context['my_students_count'] = Student.objects.filter(parent=request.user).count()
        
    return context