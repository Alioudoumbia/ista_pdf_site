from django.urls import path
from . import views

app_name = 'documents'

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path('documents/', views.DocumentListView.as_view(), name='document_list'),
    path('documents/<int:pk>/', views.DocumentDetailView.as_view(), name='document_detail'),
    path('api/search-autocomplete/', views.search_autocomplete, name='search_autocomplete'),
    path('search/', views.SearchView.as_view(), name='search'),
    path('api/autocomplete/', views.autocomplete_search, name='autocomplete'),
    path('filieres/', views.FiliereListView.as_view(), name='filiere_list'),
    path('module/<int:pk>/', views.ModuleDetailView.as_view(), name='module_detail'),
    path('api/stats/', views.statistics_view, name='stats'),
    path('upload/', views.DocumentUploadView.as_view(), name='upload'),
    path('upload/success/', views.UploadSuccessView.as_view(), name='upload_success'),
]
