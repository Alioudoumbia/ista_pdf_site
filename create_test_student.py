
import os
import django
import datetime

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ista_pdf.settings")
django.setup()

from school.models import Student, SchoolClass

def create_test_student():
    # Get class
    school_class = SchoolClass.objects.get(name="6ème Année A")
    
    # Create student
    student, created = Student.objects.get_or_create(
        first_name="Jean",
        last_name="Dupont",
        date_of_birth=datetime.date(2010, 1, 1),
        defaults={
            'place_of_birth': "Bamako",
            'father_name': "Paul Dupont",
            'mother_name': "Marie Curie",
            'school_class': school_class
        }
    )
    
    if created:
        print(f"Created student: {student}")
    else:
        print(f"Student already exists: {student}")
        # Reset parent for testing
        student.parent = None
        student.save()
        print("Reset parent to None")

if __name__ == "__main__":
    create_test_student()
