import os
import fitz  # PyMuPDF
from django.core.files.uploadedfile import UploadedFile
from PIL import Image
import io

def extract_pdf_metadata(pdf_file): 
    """Extrait les métadonnées d'un fichier PDF""" 
    metadata = { 
        'pages': 0, 
        'title': '', 
        'author': '', 
        'subject': '', 
        'keywords': '' 
    } 
    
    try: 
        # Ouvrir le PDF 
        if isinstance(pdf_file, UploadedFile): 
            pdf_file.seek(0) 
            pdf_data = pdf_file.read() 
            doc = fitz.open(stream=pdf_data, filetype="pdf") 
        else: 
            doc = fitz.open(pdf_file.path) 
        
        metadata['pages'] = doc.page_count 
        
        # Extraire les métadonnées 
        pdf_metadata = doc.metadata 
        if pdf_metadata: 
            metadata['title'] = pdf_metadata.get('title', '') 
            metadata['author'] = pdf_metadata.get('author', '') 
            metadata['subject'] = pdf_metadata.get('subject', '') 
            metadata['keywords'] = pdf_metadata.get('keywords', '') 
        
        doc.close() 
        
    except Exception as e: 
        print(f"Erreur lors de l'extraction des métadonnées: {e}") 
    
    return metadata 

def generate_pdf_thumbnail(pdf_file, output_path, size=(200, 282)): 
    """Génère une miniature à partir de la première page du PDF""" 
    try: 
        if isinstance(pdf_file, UploadedFile): 
            pdf_file.seek(0) 
            pdf_data = pdf_file.read() 
            doc = fitz.open(stream=pdf_data, filetype="pdf") 
        else: 
            doc = fitz.open(pdf_file.path) 
        
        # Récupérer la première page 
        page = doc[0] 
        
        # Rendre la page en image 
        pix = page.get_pixmap(matrix=fitz.Matrix(150/72, 150/72)) 
        
        # Convertir en PIL Image 
        img_data = pix.tobytes("png") 
        img = Image.open(io.BytesIO(img_data)) 
        
        # Redimensionner 
        img.thumbnail(size, Image.Resampling.LANCZOS) 
        
        if output_path:
            # Sauvegarder 
            # Ensure directory exists
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            img.save(output_path, 'PNG') 
            return True
        else:
            # Return bytes
            output = io.BytesIO()
            img.save(output, format='PNG')
            return output.getvalue()
        
        doc.close() 
        
    except Exception as e: 
        print(f"Erreur lors de la génération de la miniature: {e}") 
        return False
