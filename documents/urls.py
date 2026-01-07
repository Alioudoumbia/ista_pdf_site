from django.urls import path
from . import views

app_name = 'documents'

urlpatterns = [
    # Pages principales
    path('', views.HomeView.as_view(), name='home'),
    path('documents/', views.DocumentListView.as_view(), name='document_list'),
    path('document/<int:pk>/', views.DocumentDetailView.as_view(), name='document_detail'),
    
    # Recherche
    path('recherche/', views.SearchView.as_view(), name='search'),
    path('autocomplete/', views.autocomplete_search, name='autocomplete_search'),
    
    # Filières et modules
    path('filieres/', views.FiliereListView.as_view(), name='filiere_list'),
    path('module/<int:pk>/', views.ModuleDetailView.as_view(), name='module_detail'),
    
    # Upload (admin seulement)
    path('upload/', views.DocumentUploadView.as_view(), name='upload'),
    path('upload/success/', views.UploadSuccessView.as_view(), name='upload_success'),
    
    # API/Statistiques
    path('statistiques/', views.statistics_view, name='statistics'),
]
