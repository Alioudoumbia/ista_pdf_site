from django.core.mail import send_mail
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.conf import settings
from django.contrib.auth.models import User
from django.urls import reverse
from .models import Bulletin, Absence, Payment, CourseSchedule, Homework, News, Notification, Student, Grade

@receiver(post_save, sender=News)
def notify_news(sender, instance, created, **kwargs):
    if created:
        if instance.school:
            parents = User.objects.filter(
                school_profile__school=instance.school,
                school_profile__role='parent'
            ).distinct()
        else:
            parents = User.objects.filter(children__isnull=False).distinct()
        for parent in parents:
            Notification.objects.create(
                school=instance.school,
                recipient=parent,
                message=f"Nouvelle actualité : {instance.title}",
                link="/"
            )

@receiver(post_save, sender=Homework)
def notify_homework(sender, instance, created, **kwargs):
    if created and instance.school_class:
        # Récupérer tous les élèves de la classe
        students = Student.objects.filter(school_class=instance.school_class)
        
        # Envoyer un email à chaque parent et créer une notification
        for student in students:
            if student.parent:
                # In-App Notification
                link = reverse('school:child_detail', kwargs={'pk': student.pk}) + '?tab=homework'
                Notification.objects.create(
                    school=instance.school or student.school,
                    recipient=student.parent,
                    message=f"Nouveau devoir en {instance.subject} pour {student.first_name}",
                    link=link
                )

                # Email
                if student.parent.email:
                    send_mail(
                        f'Nouveau devoir : {instance.subject}',
                        f'Bonjour,\n\nUn nouveau devoir a été ajouté en {instance.subject} pour votre enfant {student.first_name}.\n\nTitre : {instance.title}\nPour le : {instance.due_date}\n\nConnectez-vous sur Mon Ecole pour plus de détails.',
                        settings.DEFAULT_FROM_EMAIL,
                        [student.parent.email],
                        fail_silently=True,
                    )

@receiver(post_save, sender=Bulletin)
def notify_bulletin(sender, instance, created, **kwargs):
    if created and instance.student.parent:
        # Email
        if instance.student.parent.email:
            send_mail(
                f'Nouveau bulletin pour {instance.student.first_name}',
                f'Bonjour,\n\nUn nouveau bulletin "{instance.title}" est disponible pour votre enfant {instance.student.first_name} {instance.student.last_name}.\n\nConnectez-vous sur Mon Ecole pour le consulter.',
                settings.DEFAULT_FROM_EMAIL,
                [instance.student.parent.email],
                fail_silently=True,
            )
        
        # In-App Notification
        link = reverse('school:child_detail', kwargs={'pk': instance.student.pk}) + '?tab=bulletins'
        Notification.objects.create(
            school=instance.school or instance.student.school,
            recipient=instance.student.parent,
            message=f"Nouveau bulletin pour {instance.student.first_name}",
            link=link
        )

@receiver(post_save, sender=Absence)
def notify_absence(sender, instance, created, **kwargs):
    if created and instance.student.parent:
        type_abs = "retard" if instance.is_late else "absence"
        # Email
        if instance.student.parent.email:
            send_mail(
                f'Nouvelle {type_abs} signalée pour {instance.student.first_name}',
                f'Bonjour,\n\nUne nouvelle {type_abs} a été signalée pour votre enfant {instance.student.first_name} le {instance.date}.\nMotif : {instance.reason}\n\nConnectez-vous sur Mon Ecole pour plus de détails.',
                settings.DEFAULT_FROM_EMAIL,
                [instance.student.parent.email],
                fail_silently=True,
            )
            
        # In-App Notification
        link = reverse('school:child_detail', kwargs={'pk': instance.student.pk}) + '?tab=absences'
        Notification.objects.create(
            school=instance.school or instance.student.school,
            recipient=instance.student.parent,
            message=f"Nouvelle {type_abs} pour {instance.student.first_name}",
            link=link
        )

@receiver(post_save, sender=Grade)
def notify_grade(sender, instance, created, **kwargs):
    if created and instance.student.parent:
        grade_type = "devoir" if instance.grade_type == 'devoir' else "composition"
        
        # Email
        if instance.student.parent.email:
            send_mail(
                f'Nouvelle note : {instance.subject.name}',
                f'Bonjour,\n\nUne nouvelle note de {grade_type} a été ajoutée en {instance.subject.name} pour votre enfant {instance.student.first_name}.\nNote : {instance.value}/20\n\nConnectez-vous sur Mon Ecole pour plus de détails.',
                settings.DEFAULT_FROM_EMAIL,
                [instance.student.parent.email],
                fail_silently=True,
            )
            
        # In-App Notification
        link = reverse('school:child_detail', kwargs={'pk': instance.student.pk}) + '?tab=grades'
        Notification.objects.create(
            school=instance.school or instance.student.school,
            recipient=instance.student.parent,
            message=f"Nouvelle note en {instance.subject.name} pour {instance.student.first_name}",
            link=link
        )

@receiver(post_save, sender=Payment)
def notify_payment(sender, instance, created, **kwargs):
    # Notification pour les retards de paiement (si le statut passe à 'late')
    if not created and instance.status == 'late' and instance.student.parent:
        # Email
        if instance.student.parent.email:
             send_mail(
                f'Rappel de paiement pour {instance.student.first_name}',
                f'Bonjour,\n\nLe paiement "{instance.title}" pour votre enfant {instance.student.first_name} est marqué comme "En retard".\nMontant : {instance.amount} FCFA\n\nMerci de régulariser la situation.',
                settings.DEFAULT_FROM_EMAIL,
                [instance.student.parent.email],
                fail_silently=True,
            )
            
        # In-App Notification
        link = reverse('school:child_detail', kwargs={'pk': instance.student.pk}) + '?tab=payments'
        Notification.objects.create(
            school=instance.school or instance.student.school,
            recipient=instance.student.parent,
            message=f"Retard de paiement pour {instance.student.first_name}",
            link=link
        )
