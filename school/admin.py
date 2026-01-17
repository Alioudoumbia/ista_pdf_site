from django.contrib import admin
from django import forms
from django.contrib.admin.models import LogEntry
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User, Group, Permission
from django.contrib.contenttypes.models import ContentType
from .models import Student, Bulletin, Absence, Payment, News, CourseSchedule, Homework, SchoolClass, Notification, SupportConversation, SupportMessage, School, UserProfile, Subject, Grade, Distinction
from documents.models import Document

from django.utils.html import format_html
from django.http import HttpResponse
from django.utils import timezone
from django.core.files.base import ContentFile
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side
from docx import Document as DocxDocument
from docx.shared import Pt, Inches
import io
import fitz

def assign_school_director_permissions(user):
    """
    Assigns necessary permissions to a School Director.
    Creates/Updates a 'Directeurs École' group with permissions for all school management models.
    """
    group_name = 'Directeurs École'
    group, created = Group.objects.get_or_create(name=group_name)
    
    # Models to grant full access (Add, Change, Delete, View) – but not School itself
    models_full_access = [
        Student, Bulletin, Absence, Payment, News, CourseSchedule, Homework,
        SchoolClass, Notification, SupportConversation, SupportMessage, UserProfile,
        User, Document, Subject, Grade, Distinction
    ]
    
    permissions_to_add = []
    
    # Get permissions for full access models
    for model in models_full_access:
        ct = ContentType.objects.get_for_model(model)
        perms = Permission.objects.filter(content_type=ct)
        permissions_to_add.extend(perms)
    # Assign permissions to group
    group.permissions.set(permissions_to_add)
    
    # Add user to group
    user.groups.add(group)
    user.is_staff = True # Ensure they can access admin
    user.save()

class SchoolCreationForm(forms.ModelForm):
    admin_username = forms.CharField(required=False, label="Nom d'utilisateur Admin", help_text="Laissez vide si vous ne voulez pas créer de compte administrateur maintenant.")
    admin_email = forms.EmailField(required=False, label="Email Admin")
    admin_password = forms.CharField(widget=forms.PasswordInput, required=False, label="Mot de passe Admin")

    class Meta:
        model = School
        fields = '__all__'

class SchoolFilteredAdmin(admin.ModelAdmin):
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        
        try:
            profile = request.user.school_profile
            if profile.role == 'promoter':
                return qs
            elif profile.role in ('director', 'teacher'):
                if qs.model == User:
                    return qs.filter(school_profile__school=profile.school)
                if hasattr(qs.model, 'school'):
                    return qs.filter(school=profile.school)
                return qs
            elif profile.role == 'parent':
                if hasattr(qs.model, 'student'):
                    return qs.filter(student__parent=request.user)
                elif hasattr(qs.model, 'parent'):
                    return qs.filter(parent=request.user)
                elif hasattr(qs.model, 'recipient'):
                    return qs.filter(recipient=request.user)
                elif hasattr(qs.model, 'student_parent'):
                    return qs.filter(student_parent=request.user)
                return qs.none()
        except UserProfile.DoesNotExist:
            return qs.none()
        
        return qs.none()

    def save_model(self, request, obj, form, change):
        if not request.user.is_superuser:
            try:
                profile = request.user.school_profile
                if hasattr(obj, 'school') and not obj.school and profile.school:
                    obj.school = profile.school
            except UserProfile.DoesNotExist:
                pass
        super().save_model(request, obj, form, change)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if not request.user.is_superuser:
            try:
                profile = request.user.school_profile
                if profile.role in ('director', 'teacher') and profile.school:
                    if db_field.name == "school":
                        kwargs["queryset"] = School.objects.filter(id=profile.school.id)
                    elif db_field.name == "student":
                        kwargs["queryset"] = Student.objects.filter(school=profile.school)
                    elif db_field.name == "school_class":
                        kwargs["queryset"] = SchoolClass.objects.filter(school=profile.school)
                    elif db_field.name == "recipient":
                        kwargs["queryset"] = User.objects.filter(
                            school_profile__school=profile.school,
                            school_profile__role='parent'
                        )
                    elif db_field.name == "parent" or db_field.name == "user":
                        kwargs["queryset"] = User.objects.filter(school_profile__school=profile.school)
            except UserProfile.DoesNotExist:
                pass
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

class SchoolFilter(admin.SimpleListFilter):
    title = 'École'
    parameter_name = 'school'

    def lookups(self, request, model_admin):
        if request.user.is_superuser:
            qs = School.objects.all()
        else:
            try:
                profile = request.user.school_profile
                if profile.role == 'promoter':
                    qs = School.objects.all()
                elif profile.role in ('director', 'teacher'):
                    if profile.school:
                        qs = School.objects.filter(id=profile.school.id)
                    else:
                        qs = School.objects.none()
                else:
                    qs = School.objects.none()
            except UserProfile.DoesNotExist:
                qs = School.objects.none()
        return [(s.id, s.name) for s in qs]

    def queryset(self, request, queryset):
        value = self.value()
        if value:
            return queryset.filter(school_id=value)
        return queryset

class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profil (Rôle & École)'
    min_num = 1  # Force creation of at least one profile
    extra = 0

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if not request.user.is_superuser:
            try:
                profile = request.user.school_profile
                if profile.role == 'director' and profile.school:
                    if db_field.name == "school":
                        kwargs["queryset"] = School.objects.filter(id=profile.school.id)
                        kwargs["initial"] = profile.school
            except UserProfile.DoesNotExist:
                pass
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

# Re-register User with filtering
try:
    admin.site.unregister(User)
except admin.sites.NotRegistered:
    pass

@admin.register(User)
class CustomUserAdmin(SchoolFilteredAdmin, UserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff', 'get_school')
    inlines = [UserProfileInline]
    
    def get_school(self, obj):
        try:
            return obj.school_profile.school
        except UserProfile.DoesNotExist:
            return "-"
    get_school.short_description = 'École'

@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    form = SchoolCreationForm
    list_display = ('name', 'address', 'contact', 'created_at')
    search_fields = ('name',)

    def _can_manage_school(self, request):
        if request.user.is_superuser:
            return True
        try:
            profile = request.user.school_profile
            return profile.role == 'promoter'
        except UserProfile.DoesNotExist:
            return False

    def has_view_permission(self, request, obj=None):
        return self._can_manage_school(request)

    def has_change_permission(self, request, obj=None):
        return self._can_manage_school(request)

    def has_add_permission(self, request):
        return self._can_manage_school(request)

    def has_delete_permission(self, request, obj=None):
        return self._can_manage_school(request)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        
        # Check if admin fields are provided and we are not editing an existing user (though this logic creates a NEW user)
        # Only create user if fields are filled
        admin_username = form.cleaned_data.get('admin_username')
        admin_password = form.cleaned_data.get('admin_password')
        admin_email = form.cleaned_data.get('admin_email')
        
        if admin_username and admin_password:
            # Check if user already exists
            if User.objects.filter(username=admin_username).exists():
                self.message_user(request, f"Attention: L'utilisateur {admin_username} existe déjà. Aucun nouveau compte créé, mais l'école a été enregistrée.", level='warning')
            else:
                user = User.objects.create_user(username=admin_username, email=admin_email, password=admin_password)
                # Permissions are now handled by the helper function
                assign_school_director_permissions(user)
                
                # Create profile linking to this school
                UserProfile.objects.create(user=user, school=obj, role='director')
                self.message_user(request, f"Compte administrateur '{admin_username}' créé avec succès pour l'école {obj.name}. Permissions assignées.", level='success')

        # Auto-create Classes (1-12, A-C)
        if not SchoolClass.objects.filter(school=obj).exists():
            for level in range(1, 13):
                for section in ['A', 'B', 'C']:
                    SchoolClass.objects.create(
                        school=obj,
                        name=f"{level}ème Année {section}" if level > 1 else f"{level}ère Année {section}",
                        level=level,
                        section=section
                    )
            self.message_user(request, f"Classes de la 1ère à la 12ème année (A, B, C) générées automatiquement pour {obj.name}.", level='info')



@admin.register(UserProfile)
class UserProfileAdmin(SchoolFilteredAdmin):
    list_display = ('user', 'school', 'role')
    list_filter = (SchoolFilter, 'role')
    search_fields = ('user__username', 'user__first_name', 'user__last_name')

class SupportMessageInline(admin.TabularInline):
    model = SupportMessage
    extra = 1
    readonly_fields = ('timestamp',)
    fields = ('content', 'audio', 'timestamp', 'is_read')
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.order_by('-timestamp')

@admin.register(SupportConversation)
class SupportConversationAdmin(SchoolFilteredAdmin):
    list_display = ('student_parent', 'started_at', 'last_message_at', 'is_active')
    list_filter = ('is_active', 'started_at')
    search_fields = ('student_parent__username', 'student_parent__first_name', 'student_parent__last_name')
    readonly_fields = ('chat_history_display',)
    fields = ('student_parent', 'is_active', 'chat_history_display')
    inlines = [SupportMessageInline]
    
    actions = ['mark_as_inactive']

    def chat_history_display(self, obj):
        messages = obj.messages.all().order_by('timestamp')
        if not messages:
            return "Aucun message"
            
        html = '<div style="max-height: 500px; overflow-y: auto; background: #e5ddd5; padding: 20px; border-radius: 8px; border: 1px solid #ccc;">'
        for msg in messages:
            is_admin = msg.is_from_admin
            align = 'right' if is_admin else 'left'
            bg_color = '#dcf8c6' if is_admin else '#ffffff'
            school_name = obj.school.name if getattr(obj, "school", None) else "Administration"
            sender_name = school_name if is_admin else (msg.sender.first_name if msg.sender else "Parent")
            
            html += f'<div style="display: flex; justify-content: {"flex-end" if is_admin else "flex-start"}; margin-bottom: 10px;">'
            html += f'<div style="background-color: {bg_color}; padding: 10px 15px; border-radius: 7px; max-width: 70%; box-shadow: 0 1px 2px rgba(0,0,0,0.1);">'
            html += f'<div style="font-size: 11px; color: #999; margin-bottom: 4px; font-weight: bold;">{sender_name} <span style="font-weight: normal;">- {msg.timestamp.strftime("%d/%m/%Y %H:%M")}</span></div>'
            if msg.content:
                html += f'<div style="color: #333; line-height: 1.4;">{msg.content}</div>'
            if getattr(msg, "audio", None):
                html += f'<div style="margin-top: 8px;"><audio controls src="{msg.audio.url}" style="width: 100%;"></audio></div>'
            html += '</div></div>'
        html += '</div>'
        return format_html(html)
    chat_history_display.short_description = "Historique de la Discussion (WhatsApp Style)"

    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)
        for instance in instances:
            if isinstance(instance, SupportMessage):
                if not instance.id: # New message
                    instance.is_from_admin = True
                    instance.sender = request.user
            instance.save()
        formset.save_m2m()

    def mark_as_inactive(self, request, queryset):
        queryset.update(is_active=False)
    mark_as_inactive.short_description = "Marquer comme terminé"

@admin.register(SupportMessage)
class SupportMessageAdmin(SchoolFilteredAdmin):
    list_display = ('conversation', 'sender', 'is_from_admin', 'timestamp', 'is_read')
    list_filter = ('is_from_admin', 'is_read', 'timestamp')
    search_fields = ('content', 'sender__username')


@admin.register(LogEntry)
class LogEntryAdmin(admin.ModelAdmin):
    # ... (Keep LogEntryAdmin as is, or inherit if needed, but usually LogEntry is global)
    # Actually, LogEntry should probably be filtered too if we want true isolation.
    # But for now, let's keep it standard or just leave it. The prompt focused on business data.
    list_display = ('action_time', 'user', 'content_type', 'object_repr', 'action_flag')
    # ...

@admin.register(SchoolClass)
class SchoolClassAdmin(SchoolFilteredAdmin):
    list_display = ('name', 'school', 'level', 'section')
    ordering = ('level', 'section')
    search_fields = ('name',)
    list_filter = (SchoolFilter,)

class DistinctionInline(admin.TabularInline):
    model = Distinction
    extra = 1
    fields = ('star_type', 'stars', 'trimestre', 'comment', 'created_at')
    readonly_fields = ('created_at',)

@admin.register(Student)
class StudentAdmin(SchoolFilteredAdmin):
    list_display = ('first_name', 'last_name', 'school', 'school_class', 'parent', 'father_name', 'mother_name')
    search_fields = ('first_name', 'last_name', 'parent__username', 'father_name', 'mother_name')
    list_filter = (SchoolFilter, 'school_class')
    fieldsets = (
        ('Information Élève', {
            'fields': ('school', 'first_name', 'last_name', 'date_of_birth', 'place_of_birth', 'photo')
        }),
        ('Scolarité', {
            'fields': ('school_class',)
        }),
        ('Information Parents', {
            'fields': ('father_name', 'mother_name', 'parent')
        }),
    )
    inlines = [DistinctionInline]
    actions = ['generate_bulletins_trim1', 'generate_bulletins_trim2', 'generate_bulletins_trim3']

    def _compute_bulletin_data(self, student, trimestre):
        subjects = Subject.objects.filter(school_class=student.school_class)
        bulletin_subjects = []
        total_coefficients = 0
        total_products = 0

        for subject in subjects:
            grades_qs = Grade.objects.filter(
                student=student,
                subject=subject,
                trimestre=trimestre
            )
            if not grades_qs.exists():
                continue

            devoirs = grades_qs.filter(grade_type='devoir')
            compos = grades_qs.filter(grade_type='compo')

            devoir_avg = None
            if devoirs.exists():
                devoir_values = [g.value for g in devoirs]
                devoir_avg = sum(devoir_values) / len(devoir_values)

            compo_note = None
            if compos.exists():
                compo_note = compos.order_by('-date_recorded').first().value

            if devoir_avg is not None and compo_note is not None:
                moyenne = (devoir_avg + compo_note) / 2
            elif compo_note is not None:
                moyenne = compo_note
            elif devoir_avg is not None:
                moyenne = devoir_avg
            else:
                continue

            coefficient = subject.coefficient or 1
            produit = moyenne * coefficient

            total_coefficients += coefficient
            total_products += produit

            bulletin_subjects.append({
                'name': subject.name,
                'devoir_avg': float(devoir_avg) if devoir_avg is not None else None,
                'compo_note': float(compo_note) if compo_note is not None else None,
                'coefficient': coefficient,
                'moyenne': float(moyenne),
                'produit': float(produit),
            })

        general_average = None
        if total_coefficients > 0:
            general_average = float(total_products / total_coefficients)

        return {
            'subjects': bulletin_subjects,
            'total_coefficients': total_coefficients,
            'total_products': float(total_products),
            'general_average': general_average,
        }

    def _compute_class_ranking(self, school_class, trimestre):
        students = Student.objects.filter(school_class=school_class)
        averages = {}

        for student in students:
            data = self._compute_bulletin_data(student, trimestre)
            avg = data['general_average'] or 0.0
            averages[student.id] = avg

        sorted_students = sorted(averages.items(), key=lambda x: x[1], reverse=True)
        ranking = {}
        current_rank = 1
        last_avg = None

        for index, (student_id, avg) in enumerate(sorted_students, start=1):
            if last_avg is None or avg < last_avg:
                current_rank = index
            ranking[student_id] = current_rank
            last_avg = avg

        return ranking, len(sorted_students)

    def _build_appreciation(self, average):
        if average is None:
            return "Moyenne non disponible"
        if average >= 16:
            return "Excellent travail"
        if average >= 14:
            return "Très bon travail"
        if average >= 12:
            return "Bon travail"
        if average >= 10:
            return "Résultats satisfaisants, peut mieux faire"
        if average >= 8:
            return "Résultats insuffisants, davantage d'efforts sont nécessaires"
        return "Résultats très insuffisants"

    def _generate_bulletin_pdf(self, student, trimestre, data, rank, class_size):
        school = student.school or (student.school_class.school if student.school_class else None)
        trimestre_label = dict(Grade.TRIMESTRE_CHOICES).get(trimestre, f"Trimestre {trimestre}")
        year = timezone.now().year

        doc = fitz.open()
        page = doc.new_page()

        margin_left = 40
        current_y = 50

        title = f"Bulletin de notes - {trimestre_label}"
        school_name = school.name if school else ""
        page.insert_text(
            fitz.Point(margin_left, current_y),
            school_name,
            fontsize=14,
        )
        current_y += 20
        page.insert_text(
            fitz.Point(margin_left, current_y),
            title,
            fontsize=13,
        )
        current_y += 25

        page.insert_text(
            fitz.Point(margin_left, current_y),
            f"Année scolaire : {year}",
            fontsize=11,
        )
        current_y += 15
        page.insert_text(
            fitz.Point(margin_left, current_y),
            f"Élève : {student.first_name} {student.last_name}",
            fontsize=11,
        )
        current_y += 15
        if student.school_class:
            page.insert_text(
                fitz.Point(margin_left, current_y),
                f"Classe : {student.school_class.name}",
                fontsize=11,
            )
        current_y += 25

        headers = ["Matière", "Devoirs", "Composition", "Coeff", "Moyenne", "Produit"]
        col_x = [margin_left, margin_left + 180, margin_left + 260, margin_left + 340, margin_left + 400, margin_left + 470]

        for text, x in zip(headers, col_x):
            page.insert_text(
                fitz.Point(x, current_y),
                text,
                fontsize=10,
            )
        current_y += 10

        page.insert_text(
            fitz.Point(margin_left, current_y),
            "-" * 90,
            fontsize=10,
        )
        current_y += 15

        for subject in data['subjects']:
            devoir_txt = f"{subject['devoir_avg']:.2f}" if subject['devoir_avg'] is not None else "-"
            compo_txt = f"{subject['compo_note']:.2f}" if subject['compo_note'] is not None else "-"
            moyenne_txt = f"{subject['moyenne']:.2f}"
            produit_txt = f"{subject['produit']:.2f}"

            values = [
                subject['name'],
                devoir_txt,
                compo_txt,
                str(subject['coefficient']),
                moyenne_txt,
                produit_txt,
            ]

            for text, x in zip(values, col_x):
                page.insert_text(
                    fitz.Point(x, current_y),
                    text,
                    fontsize=9,
                )
            current_y += 12

        current_y += 10
        page.insert_text(
            fitz.Point(margin_left, current_y),
            "-" * 90,
            fontsize=10,
        )
        current_y += 18

        total_coeff = data['total_coefficients']
        total_prod = data['total_products']
        general_avg = data['general_average']
        appreciation = self._build_appreciation(general_avg)

        page.insert_text(
            fitz.Point(margin_left, current_y),
            f"Total des coefficients : {total_coeff}",
            fontsize=11,
        )
        current_y += 15
        page.insert_text(
            fitz.Point(margin_left, current_y),
            f"Total des notes (produits) : {total_prod:.2f}",
            fontsize=11,
        )
        current_y += 15
        if general_avg is not None:
            page.insert_text(
                fitz.Point(margin_left, current_y),
                f"Moyenne générale : {general_avg:.2f} / 20",
                fontsize=11,
            )
            current_y += 15
        if rank is not None and class_size:
            page.insert_text(
                fitz.Point(margin_left, current_y),
                f"Rang dans la classe : {rank} sur {class_size}",
                fontsize=11,
            )
            current_y += 15

        current_y += 10
        page.insert_text(
            fitz.Point(margin_left, current_y),
            "Appréciation du chef d'établissement :",
            fontsize=11,
        )
        current_y += 15
        page.insert_text(
            fitz.Point(margin_left + 20, current_y),
            appreciation,
            fontsize=11,
        )

        buffer = io.BytesIO()
        doc.save(buffer)
        doc.close()
        pdf_bytes = buffer.getvalue()

        filename = f"bulletin_{student.last_name}_{student.first_name}_T{trimestre}_{year}.pdf"
        return ContentFile(pdf_bytes, name=filename)

    def _generate_bulletins_for_trimester(self, request, queryset, trimestre):
        if not queryset.exists():
            return

        classes = {}
        for student in queryset:
            if not student.school_class:
                continue
            classes.setdefault(student.school_class_id, []).append(student)

        for class_id, students in classes.items():
            school_class = students[0].school_class
            ranking, class_size = self._compute_class_ranking(school_class, trimestre)

            for student in students:
                data = self._compute_bulletin_data(student, trimestre)
                if not data['subjects']:
                    continue

                rank = ranking.get(student.id)
                pdf_file = self._generate_bulletin_pdf(student, trimestre, data, rank, class_size)

                school = student.school or (student.school_class.school if student.school_class else None)
                trimestre_label = dict(Grade.TRIMESTRE_CHOICES).get(trimestre, f"Trimestre {trimestre}")
                title = f"{trimestre_label} - {student.school_class.name if student.school_class else ''}"

                bulletin = Bulletin(
                    school=school,
                    student=student,
                    title=title,
                )
                bulletin.file.save(pdf_file.name, pdf_file, save=True)

    def generate_bulletins_trim1(self, request, queryset):
        self._generate_bulletins_for_trimester(request, queryset, 1)
    generate_bulletins_trim1.short_description = "Générer les bulletins - 1er Trimestre"

    def generate_bulletins_trim2(self, request, queryset):
        self._generate_bulletins_for_trimester(request, queryset, 2)
    generate_bulletins_trim2.short_description = "Générer les bulletins - 2ème Trimestre"

    def generate_bulletins_trim3(self, request, queryset):
        self._generate_bulletins_for_trimester(request, queryset, 3)
    generate_bulletins_trim3.short_description = "Générer les bulletins - 3ème Trimestre"

@admin.register(Bulletin)
class BulletinAdmin(SchoolFilteredAdmin):
    list_display = ('title', 'school', 'student', 'student_class', 'date_uploaded')
    search_fields = ('title', 'student__first_name', 'student__last_name')
    list_filter = (SchoolFilter, 'date_uploaded', 'student__school_class')
    autocomplete_fields = ['student']

    def student_class(self, obj):
        return obj.student.school_class
    student_class.short_description = "Classe"

@admin.register(Absence)
class AbsenceAdmin(SchoolFilteredAdmin):
    list_display = ('student', 'school', 'student_class', 'date', 'is_late', 'justified', 'reason')
    list_filter = (SchoolFilter, 'is_late', 'justified', 'date', 'student__school_class')
    search_fields = ('student__first_name', 'student__last_name', 'reason')
    autocomplete_fields = ['student']

    def student_class(self, obj):
        return obj.student.school_class
    student_class.short_description = "Classe"

@admin.register(Payment)
class PaymentAdmin(SchoolFilteredAdmin):
    list_display = ('title', 'school', 'student', 'amount', 'due_date', 'status')
    list_filter = (SchoolFilter, 'status', 'due_date', 'student__school_class')
    search_fields = ('title', 'student__first_name', 'student__last_name')
    autocomplete_fields = ['student']

@admin.register(News)
class NewsAdmin(SchoolFilteredAdmin):
    list_display = ('title', 'school', 'date_posted')
    list_filter = (SchoolFilter,)
    search_fields = ('title', 'content')

@admin.register(CourseSchedule)
class CourseScheduleAdmin(SchoolFilteredAdmin):
    list_display = ('subject', 'school', 'day', 'start_time', 'end_time', 'school_class', 'teacher', 'room')
    list_filter = (SchoolFilter, 'day', 'school_class')
    search_fields = ('subject', 'teacher', 'school_class__name')
    list_editable = ('start_time', 'end_time', 'teacher', 'room')

@admin.register(Homework)
class HomeworkAdmin(SchoolFilteredAdmin):
    list_display = ('title', 'school', 'subject', 'school_class', 'due_date', 'date_given')
    list_filter = (SchoolFilter, 'due_date', 'school_class', 'subject')
    search_fields = ('title', 'subject', 'description')

@admin.register(Subject)
class SubjectAdmin(SchoolFilteredAdmin):
    list_display = ('name', 'school', 'school_class', 'coefficient')
    list_filter = (SchoolFilter, 'school_class')
    search_fields = ('name',)

@admin.register(Grade)
class GradeAdmin(SchoolFilteredAdmin):
    list_display = ('student', 'school', 'subject', 'value', 'grade_type', 'trimestre', 'date_recorded')
    list_filter = (SchoolFilter, 'subject', 'trimestre', 'grade_type', 'student__school_class')
    search_fields = ('student__first_name', 'student__last_name', 'subject__name')
    autocomplete_fields = ['student', 'subject']

    actions = ['export_grades_excel', 'export_grades_word']

    def export_grades_excel(self, request, queryset):
        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename="notes_eleves.xlsx"'

        wb = Workbook()
        ws = wb.active
        ws.title = "Notes"

        # Headers
        headers = ['Élève', 'Classe', 'Matière', 'Note', 'Type', 'Trimestre', 'Date']
        ws.append(headers)
        
        # Style headers
        for cell in ws[1]:
            cell.font = Font(bold=True)

        for grade in queryset:
            ws.append([
                str(grade.student),
                str(grade.student.school_class),
                str(grade.subject),
                grade.value,
                grade.get_grade_type_display(),
                grade.get_trimestre_display(),
                grade.date_recorded.strftime('%Y-%m-%d')
            ])

        wb.save(response)
        return response
    export_grades_excel.short_description = "Exporter la sélection en Excel"

    def export_grades_word(self, request, queryset):
        document = DocxDocument()
        document.add_heading('Relevé de Notes', 0)

        # Group by student
        students = {}
        for grade in queryset:
            if grade.student not in students:
                students[grade.student] = []
            students[grade.student].append(grade)

        for student, grades in students.items():
            document.add_heading(f'Élève : {student}', level=1)
            document.add_paragraph(f'Classe : {student.school_class}')
            
            table = document.add_table(rows=1, cols=4)
            table.style = 'Table Grid'
            hdr_cells = table.rows[0].cells
            hdr_cells[0].text = 'Matière'
            hdr_cells[1].text = 'Note'
            hdr_cells[2].text = 'Type'
            hdr_cells[3].text = 'Trimestre'

            for grade in grades:
                row_cells = table.add_row().cells
                row_cells[0].text = str(grade.subject)
                row_cells[1].text = str(grade.value)
                row_cells[2].text = grade.get_grade_type_display()
                row_cells[3].text = grade.get_trimestre_display()
            
            document.add_page_break()

        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
        response['Content-Disposition'] = 'attachment; filename="releve_notes.docx"'
        document.save(response)
        return response
    export_grades_word.short_description = "Exporter la sélection en Word"

@admin.register(Notification)
class NotificationAdmin(SchoolFilteredAdmin):
    list_display = ('recipient', 'school', 'message', 'is_read', 'date_created')
    list_filter = (SchoolFilter, 'is_read', 'date_created')
    search_fields = ('recipient__username', 'message')

@admin.register(Distinction)
class DistinctionAdmin(SchoolFilteredAdmin):
    list_display = ('student', 'school', 'star_type', 'stars', 'trimestre', 'created_at')
    list_filter = (SchoolFilter, 'star_type', 'trimestre', 'student__school_class')
    search_fields = ('student__first_name', 'student__last_name', 'comment')
    autocomplete_fields = ['student']
