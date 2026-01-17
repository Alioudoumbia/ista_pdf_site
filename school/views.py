from django.views.generic import ListView, DetailView, FormView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.urls import reverse_lazy
from django.http import JsonResponse
from django.db.models import Sum
from .models import News, Student, CourseSchedule, Homework, Notification, SupportConversation, SupportMessage, UserProfile, School, Grade, Distinction
from documents.models import Profile
from .forms import UserUpdateForm, ProfileUpdateForm, LinkChildForm
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
import json
from collections import defaultdict
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache

class NotificationListView(LoginRequiredMixin, ListView):
    model = Notification
    template_name = 'school/notifications.html'
    context_object_name = 'notifications'
    ordering = ['-date_created']

    def get_queryset(self):
        return Notification.objects.filter(recipient=self.request.user)

@login_required
def mark_notification_read(request, pk):
    notification = get_object_or_404(Notification, pk=pk, recipient=request.user)
    notification.is_read = True
    notification.save()
    if notification.link:
        return redirect(notification.link)
    return redirect('school:notifications')

@never_cache
def check_new_notifications(request):
    """
    API endpoint to check for unread notifications via AJAX.
    Returns count and latest message.
    """
    if not request.user.is_authenticated:
        return JsonResponse({
            'count': 0,
            'latest_message': ""
        })

    unread_notifications = Notification.objects.filter(recipient=request.user, is_read=False).order_by('-date_created')
    count = unread_notifications.count()
    latest_message = ""
    if count > 0:
        latest_message = unread_notifications.first().message
    
    return JsonResponse({
        'count': count,
        'latest_message': latest_message
    })

@method_decorator(never_cache, name='dispatch')
class HomeView(LoginRequiredMixin, ListView):
    model = News
    template_name = 'school/home.html'
    context_object_name = 'news_list'
    ordering = ['-date_posted']

    def get_queryset(self):
        qs = super().get_queryset()
        try:
            profile = self.request.user.school_profile
            if profile.school:
                qs = qs.filter(school=profile.school)
        except UserProfile.DoesNotExist:
            pass
        return qs

def get_student_stats_context(student):
    distinctions = student.distinctions.all().order_by('-created_at')
    distinction_counts = {
        'academic': 0,
        'behavior': 0,
        'progress': 0,
    }
    for d in distinctions:
        if d.star_type in distinction_counts:
            distinction_counts[d.star_type] += d.stars

    if student.school_class:
        top_students = Student.objects.filter(school_class=student.school_class).annotate(
            total_stars=Sum('distinctions__stars')
        ).filter(total_stars__gt=0).order_by('-total_stars', 'last_name', 'first_name')[:3]
    else:
        top_students = []

    now = timezone.now()
    student_grades = Grade.objects.filter(student=student, date_recorded__year=now.year)
    class_grades = Grade.objects.filter(student__school_class=student.school_class, date_recorded__year=now.year)

    monthly_child = defaultdict(list)
    monthly_class = defaultdict(list)

    for g in student_grades:
        month_key = g.date_recorded.month
        monthly_child[month_key].append(float(g.value))

    for g in class_grades:
        month_key = g.date_recorded.month
        monthly_class[month_key].append(float(g.value))

    monthly_labels = []
    monthly_child_avgs = []
    monthly_class_avgs = []

    for month in sorted(monthly_child.keys()):
        child_values = monthly_child[month]
        class_values = monthly_class.get(month, [])
        if not class_values:
            class_values = child_values
        monthly_labels.append(f"{month:02d}/{now.year}")
        monthly_child_avgs.append(round(sum(child_values) / len(child_values), 2))
        monthly_class_avgs.append(round(sum(class_values) / len(class_values), 2))

    progression_trend = "none"
    progression_delta = 0
    if len(monthly_child_avgs) >= 2:
        last = monthly_child_avgs[-1]
        previous = monthly_child_avgs[-2]
        progression_delta = round(last - previous, 2)
        if progression_delta > 0:
            progression_trend = "up"
        elif progression_delta < 0:
            progression_trend = "down"
        else:
            progression_trend = "equal"

    subject_child_values = defaultdict(list)
    subject_class_values = defaultdict(list)

    for g in student_grades:
        subject_name = g.subject.name
        subject_child_values[subject_name].append(float(g.value))

    for g in class_grades:
        subject_name = g.subject.name
        subject_class_values[subject_name].append(float(g.value))

    radar_labels = []
    radar_child_avgs = []
    radar_class_avgs = []

    for subject_name in sorted(subject_child_values.keys()):
        child_vals = subject_child_values[subject_name]
        class_vals = subject_class_values.get(subject_name, [])
        if not class_vals:
            class_vals = child_vals
        radar_labels.append(subject_name)
        radar_child_avgs.append(round(sum(child_vals) / len(child_vals), 2))
        radar_class_avgs.append(round(sum(class_vals) / len(class_vals), 2))

    return {
        'distinctions': distinctions,
        'distinction_counts': distinction_counts,
        'top_distinction_students': top_students,
        'stats_monthly_labels': monthly_labels,
        'stats_monthly_child_avgs': monthly_child_avgs,
        'stats_monthly_class_avgs': monthly_class_avgs,
        'stats_progression_trend': progression_trend,
        'stats_progression_delta': progression_delta,
        'stats_radar_labels': radar_labels,
        'stats_radar_child_avgs': radar_child_avgs,
        'stats_radar_class_avgs': radar_class_avgs,
        'stats_monthly_labels_json': json.dumps(monthly_labels),
        'stats_monthly_child_avgs_json': json.dumps(monthly_child_avgs),
        'stats_monthly_class_avgs_json': json.dumps(monthly_class_avgs),
        'stats_radar_labels_json': json.dumps(radar_labels),
        'stats_radar_child_avgs_json': json.dumps(radar_child_avgs),
        'stats_radar_class_avgs_json': json.dumps(radar_class_avgs),
    }


class DashboardView(LoginRequiredMixin, ListView):
    model = Student
    template_name = 'school/dashboard.html'
    context_object_name = 'children'

    def get_queryset(self):
        return Student.objects.filter(parent=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        children = list(context['children'])
        selected_child = None
        child_param = self.request.GET.get('child')
        if child_param:
            try:
                child_id = int(child_param)
                for child in children:
                    if child.id == child_id:
                        selected_child = child
                        break
            except ValueError:
                selected_child = None
        primary_child = selected_child or (children[0] if children else None)
        context['primary_child'] = primary_child
        if primary_child:
            context.update(get_student_stats_context(primary_child))
        return context


class ChildDetailView(LoginRequiredMixin, DetailView):
    model = Student
    template_name = 'school/child_detail.html'
    context_object_name = 'child'

    def get_queryset(self):
        # Assure que le parent ne peut voir que ses propres enfants
        return Student.objects.filter(parent=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        student = self.get_object()
        context['bulletins'] = student.bulletins.all().order_by('-date_uploaded')
        context['absences'] = student.absences.all().order_by('-date')
        context['payments'] = student.payments.all().order_by('-due_date')
        context['timetable'] = CourseSchedule.objects.filter(school_class=student.school_class).order_by('day', 'start_time')
        context['homeworks'] = Homework.objects.filter(school_class=student.school_class).order_by('-due_date')
        context['grades'] = student.grades.all().order_by('-date_recorded')
        return context

class LinkChildView(LoginRequiredMixin, FormView):
    template_name = 'school/link_child.html'
    form_class = LinkChildForm

    def form_valid(self, form):
        last_name = form.cleaned_data['last_name']
        date_of_birth = form.cleaned_data['date_of_birth']
        
        # Case insensitive search for last name
        students = Student.objects.filter(
            last_name__iexact=last_name,
            date_of_birth=date_of_birth
        )

        if not students.exists():
            messages.error(self.request, "Aucun enfant trouvé avec ces informations.")
            return self.form_invalid(form)
        
        # Assuming unique match or taking the first one for now?
        # Ideally, should handle multiple matches, but logic implies one child per exact DOB+Name usually.
        # Let's take the first one that isn't linked to current user?
        # Or just the first one.
        student = students.first()

        if student.parent == self.request.user:
            messages.info(self.request, "Cet enfant est déjà lié à votre compte.")
            return redirect('school:dashboard')
        
        if student.parent is not None:
             # Already linked to SOMEONE ELSE
             messages.error(self.request, "Cet enfant est déjà lié à un autre compte parent. Contactez l'administration.")
             return self.form_invalid(form)

        # Proceed to confirmation
        # We can store ID in session to be safe
        self.request.session['link_child_id'] = student.id
        return redirect('school:confirm_link_child')

@login_required
def confirm_link_child(request):
    student_id = request.session.get('link_child_id')
    if not student_id:
        return redirect('school:link_child')
    
    student = get_object_or_404(Student, id=student_id)
    
    if request.method == 'POST':
        # Finalize link
        student.parent = request.user
        student.save()
        del request.session['link_child_id']
        messages.success(request, f"L'enfant {student.first_name} {student.last_name} a été ajouté à votre compte avec succès !")
        return redirect('school:dashboard')
    
    return render(request, 'school/confirm_link_child.html', {'student': student})

@login_required
def profile(request):
    # Ensure profile exists
    if not hasattr(request.user, 'profile'):
        Profile.objects.create(user=request.user)

    if request.method == 'POST':
        # u_form removed for simplicity - we don't want users changing their basic info here
        p_form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user.profile)
        
        if p_form.is_valid():
            p_form.save()
            messages.success(request, f'Votre photo de profil a été mise à jour !')
            return redirect('school:profile')
    else:
        # We still pass u_form for display, but it won't be processed on POST
        u_form = UserUpdateForm(instance=request.user)
        p_form = ProfileUpdateForm(instance=request.user.profile)

    context = {
        'u_form': u_form,
        'p_form': p_form
    }

    return render(request, 'school/profile.html', context)

from django.views.decorators.csrf import csrf_exempt
from .ai_logic import process_ai_query
import json

@csrf_exempt
def api_support_chat(request):
    """
    API endpoint for Support Chat (replaces AI Assistant).
    GET: List messages
    POST: Send message
    """
    # Auth check
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required'}, status=401)
    
    user = request.user

    if request.method == 'GET':
        conversation = SupportConversation.objects.filter(student_parent=user, is_active=True).first()
        messages_data = []
        if conversation:
            msgs = conversation.messages.all().order_by('timestamp')
            for m in msgs:
                messages_data.append({
                    'id': m.id,
                    'content': m.content,
                    'is_from_admin': m.is_from_admin,
                    'timestamp': m.timestamp.isoformat(),
                    'is_read': m.is_read,
                    'audio_url': m.audio.url if getattr(m, "audio", None) else None
                })
        return JsonResponse({'messages': messages_data})

    if request.method == 'POST':
        try:
            audio_file = None
            content = ''

            if request.content_type and request.content_type.startswith('multipart/form-data'):
                audio_file = request.FILES.get('audio')
                content = (request.POST.get('content') or '').strip()
                if not audio_file and not content:
                    return JsonResponse({'error': 'Empty content'}, status=400)
            else:
                raw_body = request.body.decode('utf-8') if request.body else ''
                data = json.loads(raw_body or '{}')
                content = (data.get('content') or data.get('query') or '').strip()
                if not content:
                    return JsonResponse({'error': 'Empty content'}, status=400)
            
            school = None
            try:
                profile = user.school_profile
                school = profile.school
            except UserProfile.DoesNotExist:
                pass
            
            conversation, created = SupportConversation.objects.get_or_create(
                student_parent=user, 
                is_active=True,
                defaults={'student_parent': user, 'school': school}
            )
            
            if conversation.school is None and school is not None:
                conversation.school = school
                conversation.save(update_fields=['school', 'last_message_at'])
            
            msg = SupportMessage.objects.create(
                conversation=conversation,
                sender=user,
                is_from_admin=False,
                content=content,
                audio=audio_file
            )
            
            return JsonResponse({
                'status': 'sent',
                'message': {
                    'id': msg.id,
                    'content': msg.content,
                    'timestamp': msg.timestamp.isoformat(),
                    'is_from_admin': False,
                    'audio_url': msg.audio.url if getattr(msg, "audio", None) else None
                }
            })
        except Exception as e:
            return JsonResponse({'response': f"Erreur: {str(e)}"}, status=500)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)

from django.views.decorators.cache import never_cache

@never_cache
def check_version(request):
    """
    API endpoint to check for app updates.
    """
    download_url = request.build_absolute_uri('/media/Mon_Ecole.apk')
    
    return JsonResponse({
        'latest_version': '1.0.10',
        'force_update': True,
        'download_url': download_url,
        'message': 'Mise à jour v1.0.10 : Correction finale upload fichiers (File Picker).'
    })

@csrf_exempt
def api_login(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            username = data.get('username')
            password = data.get('password')
            
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                
                school_id = None
                school_name = None
                role = 'parent'
                
                try:
                    profile = user.school_profile
                    if profile.school:
                        school_id = profile.school.id
                        school_name = profile.school.name
                    role = profile.role
                except UserProfile.DoesNotExist:
                    pass
                
                return JsonResponse({
                    'success': True,
                    'user_id': user.id,
                    'username': user.username,
                    'school_id': school_id,
                    'school_name': school_name,
                    'role': role
                })
            else:
                return JsonResponse({'success': False, 'error': 'Identifiants invalides'}, status=401)
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)
    return JsonResponse({'error': 'Method not allowed'}, status=405)

@csrf_exempt
def api_register(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            username = data.get('username')
            password = data.get('password')
            email = data.get('email', '')
            school_id = data.get('school_id')
            
            if not username or not password or not school_id:
                return JsonResponse({'success': False, 'error': 'Champs manquants'}, status=400)
                
            if User.objects.filter(username=username).exists():
                 return JsonResponse({'success': False, 'error': 'Nom d\'utilisateur déjà pris'}, status=400)
            
            try:
                school = School.objects.get(id=school_id)
            except School.DoesNotExist:
                 return JsonResponse({'success': False, 'error': 'École invalide'}, status=400)

            user = User.objects.create_user(username=username, email=email, password=password)
            
            # Create UserProfile
            UserProfile.objects.create(user=user, school=school, role='parent')
            
            return JsonResponse({
                'success': True, 
                'user_id': user.id,
                'message': 'Compte créé avec succès'
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)
    return JsonResponse({'error': 'Method not allowed'}, status=405)

def api_schools(request):
    schools = School.objects.all().values('id', 'name')
    return JsonResponse({'schools': list(schools)})
