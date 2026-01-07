import os
from django.core.exceptions import ValidationError

def validate_pdf_extension(value):
    ext = os.path.splitext(value.name)[1]
    valid_extensions = ['.pdf']
    if not ext.lower() in valid_extensions:
        raise ValidationError('Type de fichier non supporté. Seuls les fichiers PDF sont acceptés.')
