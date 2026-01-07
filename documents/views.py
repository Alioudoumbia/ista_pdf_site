from django.shortcuts import render, get_object_or_404
from django.views.generic import TemplateView, ListView, DetailView
from django.db.models import Q
from django.http import JsonResponse
from .models import Document, Filiere, Module, Categorie, Annee, Enseignant

class HomeView(TemplateView):
    template_name = 'documents/index.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['total_documents'] = Document.objects.count()
        context['latest_documents'] = Document.objects.select_related('module', 'annee').order_by('-date_upload')[:6]
        context['filieres'] = Filiere.objects.all()
        context['categories'] = Categorie.objects.all()
        return context

class DocumentListView(ListView):
    model = Document
    template_name = 'documents/document_list.html'
    context_object_name = 'documents'
    paginate_by = 12

    def get_queryset(self):
        queryset = Document.objects.select_related('module', 'annee', 'categorie', 'enseignant').all()
        
        # Filtering
        q = self.request.GET.get('q')
        if q:
            queryset = queryset.filter(
                Q(titre__icontains=q) | 
                Q(description__icontains=q) |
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
            queryset = queryset.filter(annee_id=annee_id)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filieres'] = Filiere.objects.all()
        context['modules'] = Module.objects.all()
        context['categories'] = Categorie.objects.all()
        context['annees'] = Annee.objects.all()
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
