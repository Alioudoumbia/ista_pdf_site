# ISTA TechnoLab PDF Sharing

Application Django pour le partage de documents PDF (cours, TP, examens) pour l'ISTA TechnoLab.

## Structure du projet

Le projet a été restructuré comme suit :

- `ista_pdf_site/` : Racine du projet
  - `ista_pdf/` : Dossier de configuration Django (settings, urls, wsgi, asgi)
  - `documents/` : Application principale contenant la logique métier (models, views, templates)
  - `static/` : Fichiers statiques globaux
  - `media/` : Fichiers uploadés (PDFs)
  - `templates/` : Templates globaux (base.html)

## Installation

1.  **Prérequis**
    - Python 3.8+
    - pip

2.  **Installation des dépendances**
    ```bash
    pip install -r requirements.txt
    ```

3.  **Configuration de la base de données**
    ```bash
    python manage.py migrate
    ```

4.  **Création d'un superutilisateur (pour l'admin)**
    ```bash
    python manage.py createsuperuser
    ```

5.  **Lancement du serveur de développement**
    ```bash
    python manage.py runserver
    ```

## Fonctionnalités

- **Interface Admin** : Gestion complète des filières, modules, enseignants et documents.
- **Interface Étudiant** :
    - Page d'accueil avec recherche.
    - Liste des documents avec filtres (Année, Filière, Module, Catégorie).
    - Prévisualisation des PDF.
    - Dark mode (via Tailwind CSS).

## Développement

- Les fichiers statiques (CSS/JS) sont gérés via Tailwind CSS.
- Les fichiers uploadés sont stockés dans le dossier `media/`.
