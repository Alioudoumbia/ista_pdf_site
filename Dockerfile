# Utiliser une image Python officielle légère
FROM python:3.12-slim

# Définir les variables d'environnement
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1
ENV APP_HOME /app

# Définir le répertoire de travail
WORKDIR $APP_HOME

# Installer les dépendances système nécessaires
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copier le fichier des dépendances
COPY requirements.txt .

# Installer les dépendances Python
RUN pip install --no-cache-dir -r requirements.txt

# Copier le reste du code de l'application
COPY . .

# Collecter les fichiers statiques (avec une fausse clé secrète pour le build)
RUN SECRET_KEY=dummy_secret_key_for_build python manage.py collectstatic --noinput

# Exposer le port (Cloud Run utilise la variable PORT, par défaut 8080)
ENV PORT 8080

# Commande de lancement avec Gunicorn
CMD exec gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 8 --timeout 0 ista_pdf.wsgi:application
