from django.urls import path
from . import views

app_name = 'documents'

urlpatterns = [
    # Routes fournies par l'utilisateur
    path('', views.HomeView.as_view(), name='home'),
    path('about/', views.AboutView.as_view(), name='about'),
    path('documents/', views.DocumentListView.as_view(), name='document_list'),
    path('document/<int:pk>/', views.DocumentDetailView.as_view(), name='document_detail'),
    path('upload/', views.DocumentUploadView.as_view(), name='upload'),
    path('filieres/', views.FiliereListView.as_view(), name='filiere_list'),
    path('modules/<int:filiere_id>/', views.ModuleListView.as_view(), name='module_list'),
    path('search/', views.search_view, name='search'),

    # Routes supplémentaires nécessaires pour les fonctionnalités existantes
    path('module/<int:pk>/', views.ModuleDetailView.as_view(), name='module_detail'),
    path('autocomplete/', views.autocomplete_search, name='autocomplete_search'),
    path('upload/success/', views.UploadSuccessView.as_view(), name='upload_success'),
    path('statistiques/', views.statistics_view, name='statistics'),
    path('toggle-dark-mode/', views.toggle_dark_mode, name='toggle_dark_mode'),
    
    # Authentification et Profil
    path('register/', views.register, name='register'),
    path('profile/', views.profile_view, name='profile'),
    path('profile/update/', views.profile_update, name='profile_update'),
]