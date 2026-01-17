
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ista_pdf.settings")
django.setup()

from school.models import SchoolClass

def create_classes():
    sections = ['A', 'B', 'C']
    for level in range(1, 13):
        for section in sections:
            name = f"{level}ère Année {section}" if level == 1 else f"{level}ème Année {section}"
            SchoolClass.objects.get_or_create(
                name=name,
                level=level,
                section=section
            )
            print(f"Created/Verified: {name}")

if __name__ == "__main__":
    create_classes()
