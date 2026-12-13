from django.conf import settings

def global_context(request):
    """Provides application-wide context to all templates."""
    is_candidate = False
    is_recruiter = False
    is_admin = False
    profile = None
    
    if request.user.is_authenticated:
        is_candidate = getattr(request.user, 'role', '') == 'candidate'
        is_recruiter = getattr(request.user, 'role', '') == 'recruiter'
        is_admin = getattr(request.user, 'role', '') == 'admin' or request.user.is_superuser
        if is_candidate and hasattr(request.user, 'candidate_profile'):
            profile = request.user.candidate_profile
        elif is_recruiter and hasattr(request.user, 'recruiter_profile'):
            profile = request.user.recruiter_profile

    return {
        'APP_NAME': 'Smart Job Recommendation AI',
        'APP_VERSION': '2.0.0 Web Edition',
        'is_candidate': is_candidate,
        'is_recruiter': is_recruiter,
        'is_admin': is_admin,
        'user_profile': profile,
        'has_gemini_key': bool(getattr(settings, 'GEMINI_API_KEY', '')),
        'gemini_model_name': getattr(settings, 'GEMINI_MODEL', 'gemini-2.5-flash'),
    }
