from django.core.exceptions import ValidationError 
import os 

def validate_pdf_file(value): 
    """Valide que le fichier est bien un PDF""" 
    ext = os.path.splitext(value.name)[1].lower() 
    valid_extensions = ['.pdf'] 
    
    if ext not in valid_extensions: 
        raise ValidationError('Seuls les fichiers PDF sont autorisés.') 

def validate_file_size(value): 
    """Valide la taille du fichier (max 10MB)""" 
    filesize = value.size 
    max_size = 10 * 1024 * 1024  # 10MB 
    
    if filesize > max_size: 
        raise ValidationError(f"La taille maximale du fichier est de 10MB. Votre fichier: {filesize/1024/1024:.1f}MB") 
    
    if filesize == 0: 
        raise ValidationError("Le fichier est vide")
