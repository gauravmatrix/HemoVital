from .models import GlobalSetting

def global_settings(request):
    """Add global settings to all templates"""
    return {
        'global_settings': GlobalSetting.load(),
        'site_name': 'HemoVital',
        'support_email': 'support@hemovital.com',
    }