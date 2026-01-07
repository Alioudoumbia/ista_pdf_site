from django.urls import path
from . import views

app_name = 'documents'

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path('documents/', views.DocumentListView.as_view(), name='document_list'),
    path('documents/<int:pk>/', views.DocumentDetailView.as_view(), name='document_detail'),
    path('api/search-autocomplete/', views.search_autocomplete, name='search_autocomplete'),
]
