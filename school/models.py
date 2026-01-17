from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.urls import reverse

class School(models.Model):
    name = models.CharField(max_length=200, verbose_name="Nom de l'école")
    address = models.TextField(verbose_name="Adresse")
    contact = models.CharField(max_length=100, verbose_name="Contact")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")

    class Meta:
        verbose_name = "École"
        verbose_name_plural = "Écoles"

    def __str__(self):
        return self.name

class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('promoter', 'Promoteur'),
        ('director', 'Directeur'),
        ('teacher', 'Enseignant'),
        ('parent', 'Parent'),
        ('student', 'Élève'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='school_profile')
    school = models.ForeignKey(School, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="École")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='parent', verbose_name="Rôle")

    class Meta:
        verbose_name = "Profil Utilisateur"
        verbose_name_plural = "Profils Utilisateurs"

    def __str__(self):
        school_name = self.school.name if self.school else "Aucune école"
        return f"{self.user.username} - {self.role} ({school_name})"

class News(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True, blank=True, verbose_name="École")
    title = models.CharField(max_length=200, verbose_name="Titre")
    content = models.TextField(verbose_name="Contenu")
    image = models.ImageField(upload_to='news/', blank=True, null=True, verbose_name="Image")
    date_posted = models.DateTimeField(default=timezone.now, verbose_name="Date de publication")

    class Meta:
        verbose_name = "Actualité"
        verbose_name_plural = "Actualités"
        ordering = ['-date_posted']

    def __str__(self):
        return self.title

class SchoolClass(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True, blank=True, verbose_name="École")
    name = models.CharField(max_length=50, verbose_name="Nom de la classe")
    level = models.IntegerField(verbose_name="Niveau (1-12)")
    section = models.CharField(max_length=1, verbose_name="Section (A, B, C)")

    class Meta:
        verbose_name = "Classe"
        verbose_name_plural = "Classes"
        ordering = ['level', 'section']
        unique_together = ['school', 'name']  # Ensure uniqueness per school

    def __str__(self):
        return self.name

class Student(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True, blank=True, verbose_name="École")
    first_name = models.CharField(max_length=100, verbose_name="Prénom")
    last_name = models.CharField(max_length=100, verbose_name="Nom")
    date_of_birth = models.DateField(verbose_name="Date de naissance")
    place_of_birth = models.CharField(max_length=100, verbose_name="Lieu de naissance", default="")
    father_name = models.CharField(max_length=100, verbose_name="Nom du père", default="")
    mother_name = models.CharField(max_length=100, verbose_name="Nom de la mère", default="")
    school_class = models.ForeignKey(SchoolClass, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Classe")
    parent = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='children', verbose_name="Parent")
    photo = models.ImageField(upload_to='students/', blank=True, null=True, verbose_name="Photo")

    class Meta:
        verbose_name = "Élève"
        verbose_name_plural = "Élèves"

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def classe(self):
        return self.school_class.name if self.school_class else "Non assignée"

class Bulletin(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True, blank=True, verbose_name="École")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='bulletins', verbose_name="Élève")
    title = models.CharField(max_length=100, verbose_name="Titre (ex: 1er Trimestre)")
    file = models.FileField(upload_to='bulletins/', verbose_name="Fichier PDF")
    date_uploaded = models.DateTimeField(auto_now_add=True, verbose_name="Date d'ajout")

    class Meta:
        verbose_name = "Bulletin"
        verbose_name_plural = "Bulletins"
        ordering = ['-date_uploaded']

    def __str__(self):
        return f"{self.title} - {self.student}"

class Absence(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True, blank=True, verbose_name="École")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='absences', verbose_name="Élève")
    date = models.DateField(verbose_name="Date")
    reason = models.CharField(max_length=200, blank=True, verbose_name="Motif")
    is_late = models.BooleanField(default=False, verbose_name="Est un retard ?")
    justified = models.BooleanField(default=False, verbose_name="Justifiée ?")

    class Meta:
        verbose_name = "Absence/Retard"
        verbose_name_plural = "Absences et Retards"
        ordering = ['-date']

    def __str__(self):
        type_abs = "Retard" if self.is_late else "Absence"
        return f"{type_abs} - {self.student} ({self.date})"

class Payment(models.Model):
    STATUS_CHOICES = [
        ('paid', 'Payé'),
        ('pending', 'En attente'),
        ('late', 'En retard'),
    ]

    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True, blank=True, verbose_name="École")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='payments', verbose_name="Élève")
    title = models.CharField(max_length=100, verbose_name="Titre (ex: Frais Octobre)")
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Montant (FCFA)")
    due_date = models.DateField(verbose_name="Date limite")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="Statut")
    date_paid = models.DateField(blank=True, null=True, verbose_name="Date de paiement")

    class Meta:
        verbose_name = "Paiement"
        verbose_name_plural = "Paiements"

class SupportConversation(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True, blank=True, verbose_name="École")
    student_parent = models.ForeignKey(User, on_delete=models.CASCADE, related_name='support_conversations', verbose_name="Parent")
    started_at = models.DateTimeField(auto_now_add=True, verbose_name="Début de conversation")
    last_message_at = models.DateTimeField(auto_now=True, verbose_name="Dernier message")
    is_active = models.BooleanField(default=True, verbose_name="Active")

    class Meta:
        verbose_name = "Conversation Support"
        verbose_name_plural = "Conversations Support"
        ordering = ['-last_message_at']

    def __str__(self):
        return f"Conv: {self.student_parent.username} ({self.started_at.strftime('%d/%m/%Y')})"

class SupportMessage(models.Model):
    conversation = models.ForeignKey(SupportConversation, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Expéditeur")
    is_from_admin = models.BooleanField(default=False, verbose_name="Est Admin ?")
    content = models.TextField(verbose_name="Message")
    audio = models.FileField(upload_to='support_audio/', null=True, blank=True, verbose_name="Message vocal")
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name="Date")
    is_read = models.BooleanField(default=False, verbose_name="Lu ?")

    class Meta:
        verbose_name = "Message Support"
        verbose_name_plural = "Messages Support"
        ordering = ['timestamp']

    def __str__(self):
        return f"Msg: {self.content[:20]}..."

class CourseSchedule(models.Model):
    DAYS = [
        ('Lundi', 'Lundi'),
        ('Mardi', 'Mardi'),
        ('Mercredi', 'Mercredi'),
        ('Jeudi', 'Jeudi'),
        ('Vendredi', 'Vendredi'),
        ('Samedi', 'Samedi'),
    ]
    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True, blank=True, verbose_name="École")
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, verbose_name="Classe", null=True, blank=True)
    subject = models.CharField(max_length=100, verbose_name="Matière")
    day = models.CharField(max_length=10, choices=DAYS, verbose_name="Jour")
    start_time = models.TimeField(verbose_name="Heure de début")
    end_time = models.TimeField(verbose_name="Heure de fin")
    teacher = models.CharField(max_length=100, blank=True, verbose_name="Enseignant")
    room = models.CharField(max_length=50, blank=True, verbose_name="Salle")

    class Meta:
        verbose_name = "Emploi du temps"
        verbose_name_plural = "Emplois du temps"
        ordering = ['day', 'start_time']

    def __str__(self):
        return f"{self.school_class} - {self.day} - {self.subject}"

class Homework(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True, blank=True, verbose_name="École")
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, verbose_name="Classe", null=True, blank=True)
    subject = models.CharField(max_length=100, verbose_name="Matière")
    title = models.CharField(max_length=200, verbose_name="Titre/Devoir")
    description = models.TextField(blank=True, verbose_name="Description")
    due_date = models.DateField(verbose_name="Pour le")
    date_given = models.DateField(auto_now_add=True, verbose_name="Donné le")

    class Meta:
        verbose_name = "Cahier de texte"
        verbose_name_plural = "Cahiers de texte"
        ordering = ['-due_date']

    def __str__(self):
        return f"{self.subject} - {self.due_date}"

class Notification(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True, blank=True, verbose_name="École")
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications', verbose_name="Destinataire")
    message = models.CharField(max_length=255, verbose_name="Message")
    link = models.CharField(max_length=200, blank=True, null=True, verbose_name="Lien")
    is_read = models.BooleanField(default=False, verbose_name="Lu ?")
    date_created = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")

    class Meta:
        verbose_name = "Notification"
        verbose_name_plural = "Notifications"
        ordering = ['-date_created']

    def __str__(self):
        return f"Notif pour {self.recipient}: {self.message}"

class Subject(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True, blank=True, verbose_name="École")
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name='subjects', verbose_name="Classe")
    name = models.CharField(max_length=100, verbose_name="Nom de la matière")
    coefficient = models.IntegerField(default=1, verbose_name="Coefficient")

    class Meta:
        verbose_name = "Matière"
        verbose_name_plural = "Matières"
        unique_together = ['school_class', 'name']

    def __str__(self):
        return f"{self.name} ({self.school_class.name})"

class Grade(models.Model):
    TYPE_CHOICES = [
        ('devoir', 'Devoir'),
        ('compo', 'Composition'),
    ]
    TRIMESTRE_CHOICES = [
        (1, '1er Trimestre'),
        (2, '2ème Trimestre'),
        (3, '3ème Trimestre'),
    ]

    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True, blank=True, verbose_name="École")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='grades', verbose_name="Élève")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='grades', verbose_name="Matière")
    value = models.DecimalField(max_digits=5, decimal_places=2, verbose_name="Note / 20")
    grade_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='devoir', verbose_name="Type")
    trimestre = models.IntegerField(choices=TRIMESTRE_CHOICES, default=1, verbose_name="Trimestre")
    date_recorded = models.DateTimeField(auto_now_add=True, verbose_name="Date d'enregistrement")

    class Meta:
        verbose_name = "Note"
        verbose_name_plural = "Notes"

    def __str__(self):
        return f"{self.student} - {self.subject} : {self.value}"

class Distinction(models.Model):
    STAR_TYPE_CHOICES = [
        ('academic', 'Étoile Académique'),
        ('behavior', 'Étoile du Comportement'),
        ('progress', 'Étoile de la Progression'),
    ]

    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True, blank=True, verbose_name="École")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='distinctions', verbose_name="Élève")
    star_type = models.CharField(max_length=20, choices=STAR_TYPE_CHOICES, verbose_name="Type d'étoile")
    stars = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(5)], verbose_name="Nombre d'étoiles")
    trimestre = models.IntegerField(choices=Grade.TRIMESTRE_CHOICES, default=1, verbose_name="Trimestre")
    comment = models.TextField(blank=True, verbose_name="Commentaire")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date d'attribution")

    class Meta:
        verbose_name = "Distinction"
        verbose_name_plural = "Distinctions"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_star_type_display()} - {self.student}"


@receiver(post_save, sender=Distinction)
def create_distinction_notification(sender, instance, created, **kwargs):
    if not created:
        return
    student = instance.student
    parent = student.parent
    if not parent:
        return
    school = instance.school or student.school
    star_label = instance.get_star_type_display()
    message = f"Félicitations ! {student.first_name} {student.last_name} a reçu une {star_label.lower()}."
    link = reverse('school:child_detail', kwargs={'pk': student.pk})
    Notification.objects.create(
        school=school,
        recipient=parent,
        message=message,
        link=link
    )
