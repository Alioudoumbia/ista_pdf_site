def site_settings(request):
    """
    Context processor to add site-wide settings to the context.
    """
    return {
        'SITE_NAME': 'ISTA TechnoLab PDF',
    }
