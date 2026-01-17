from django import template
from school.models import UserProfile

register = template.Library()

@register.simple_tag(takes_context=True)
def get_user_school_name(context):
    request = context.get('request')
    if not request or not request.user.is_authenticated:
        return "Administration"
    
    if request.user.is_superuser:
        return "Administration Générale - Mon École Pro"
        
    try:
        profile = request.user.school_profile
        if profile.school:
            return f"Administration - {profile.school.name}"
        elif profile.role == 'promoter':
             return "Administration - Promoteur"
    except (UserProfile.DoesNotExist, AttributeError):
        pass
        
    return "Administration"
