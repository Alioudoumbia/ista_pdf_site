from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import TemplateView, ListView, DetailView, CreateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.db.models import Q, Count, F
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_cookie
from django.urls import reverse, reverse_lazy
import json
from .models import Document, Filiere, Module, CategorieDocument, AnneeScolaire, Enseignant
from .forms import DocumentUploadForm, DocumentFilterForm

class HomeView(TemplateView):
    template_name = 'documents/index.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['total_documents'] = Document.objects.count()
        context['latest_documents'] = Document.objects.select_related('module', 'annee_scolaire').order_by('-date_upload')[:6]
        context['filieres'] = Filiere.objects.all()
        context['categories'] = CategorieDocument.objects.all()
        return context

class DocumentListView(ListView):
    model = Document
    template_name = 'documents/document_list.html'
    context_object_name = 'documents'
    paginate_by = 12

    def get_queryset(self):
        queryset = Document.objects.filter(est_public=True).select_related('module', 'annee_scolaire', 'categorie', 'enseignant')
        
        q = self.request.GET.get('q')
        if q:
            queryset = queryset.filter(
                Q(titre__icontains=q) | 
                Q(description__icontains=q) |
                Q(mots_cles__icontains=q) |
                Q(module__nom__icontains=q) |
                Q(enseignant__nom__icontains=q)
            )
        filiere_id = self.request.GET.get('filiere')
        if filiere_id:
            queryset = queryset.filter(module__filiere_id=filiere_id)
        module_id = self.request.GET.get('module')
        if module_id:
            queryset = queryset.filter(module_id=module_id)
        categorie_id = self.request.GET.get('categorie')
        if categorie_id:
            queryset = queryset.filter(categorie_id=categorie_id)
        annee_id = self.request.GET.get('annee')
        if annee_id:
            queryset = queryset.filter(annee_scolaire_id=annee_id)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filieres'] = Filiere.objects.all()
        context['modules'] = Module.objects.all()
        context['categories'] = CategorieDocument.objects.all()
        context['annees'] = AnneeScolaire.objects.all()
        # Keep filter params
        context['current_filters'] = self.request.GET.dict()
        return context

class DocumentDetailView(DetailView):
    model = Document
    template_name = 'documents/document_detail.html'
    context_object_name = 'document'

    def get_object(self):
        obj = super().get_object()
        # Increment views
        obj.nombre_vues += 1
        obj.save()
        return obj

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Similar documents based on Module
        context['related_documents'] = Document.objects.filter(
            module=self.object.module
        ).exclude(id=self.object.id)[:4]
        return context

def search_autocomplete(request):
    q = request.GET.get('term', '')
    documents = Document.objects.filter(titre__icontains=q)[:10]
    results = [{'id': doc.id, 'label': doc.titre, 'value': doc.titre} for doc in documents]
    return JsonResponse(results, safe=False)

class UploadSuccessView(TemplateView):
    template_name = 'documents/upload_success.html'

class SearchView(ListView):
    template_name = 'documents/search.html'
    context_object_name = 'documents'
    paginate_by = 10

    def get_queryset(self):
        query = self.request.GET.get('q', '')
        if query:
            return Document.objects.filter(
                Q(titre__icontains=query) |
                Q(description__icontains=query) |
                Q(mots_cles__icontains=query) |
                Q(module__nom__icontains=query) |
                Q(enseignant__nom__icontains=query) |
                Q(enseignant__prenom__icontains=query)
            ).filter(est_public=True).select_related('module', 'categorie')
        return Document.objects.none()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['query'] = self.request.GET.get('q', '')
        context['total_results'] = self.get_queryset().count()
        return context

def autocomplete_search(request):
    query = request.GET.get('q', '')
    results = []
    if query and len(query) >= 2:
        documents = Document.objects.filter(
            Q(titre__icontains=query) |
            Q(description__icontains=query) |
            Q(mots_cles__icontains=query)
        ).filter(est_public=True).select_related('module')[:5]
        for doc in documents:
            results.append({
                'type': 'document',
                'titre': doc.titre,
                'module': str(doc.module),
                'url': doc.get_absolute_url(),
                'categorie': doc.categorie.nom if doc.categorie else '',
            })
        modules = Module.objects.filter(Q(nom__icontains=query))[:3]
        for module in modules:
            results.append({
                'type': 'module',
                'titre': module.nom,
                'filiere': str(module.filiere),
                'url': reverse('documents:module_detail', args=[module.id]),
            })
    return JsonResponse(results, safe=False)

class FiliereListView(ListView):
    model = Filiere
    template_name = 'documents/filiere_list.html'
    context_object_name = 'filieres'

    def get_queryset(self):
        return Filiere.objects.annotate(
            doc_count=Count('modules__documents')
        ).order_by('nom')

class ModuleDetailView(DetailView):
    model = Module
    template_name = 'documents/module_detail.html'
    context_object_name = 'module'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['documents'] = Document.objects.filter(
            module=self.object,
            est_public=True
        ).select_related('categorie', 'enseignant').order_by('-date_upload')
        return context

def statistics_view(request):
    stats = {
        'total_documents': Document.objects.filter(est_public=True).count(),
        'total_filieres': Filiere.objects.count(),
        'total_modules': Module.objects.count(),
        'total_enseignants': Enseignant.objects.count(),
        'documents_par_categorie': list(
            CategorieDocument.objects.annotate(
                count=Count('documents')
            ).values('nom', 'count').order_by('-count')
        ),
        'documents_par_filiere': list(
            Filiere.objects.annotate(
                count=Count('modules__documents')
            ).values('nom', 'count').order_by('-count')
        ),
        'documents_recents': list(
            Document.objects.filter(est_public=True)
            .order_by('-date_upload')[:10]
            .values('titre', 'date_upload', 'module__nom')
        ),
    }
    return JsonResponse(stats)

class DocumentUploadView(LoginRequiredMixin, CreateView):
    model = Document
    form_class = DocumentUploadForm
    template_name = 'documents/upload.html'
    success_url = reverse_lazy('documents:upload_success')

    def form_valid(self, form):
        form.instance.upload_par = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, f"Document '{form.instance.titre}' uploadé avec succès!")
        return response
