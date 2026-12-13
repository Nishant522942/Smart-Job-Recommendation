from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, CandidateProfile, RecruiterProfile, Job, JobApplication, SavedJob, AIInteraction

@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'is_staff')
    list_filter = ('role', 'is_staff', 'is_superuser', 'is_active')
    fieldsets = UserAdmin.fieldsets + (
        ('Platform Role', {'fields': ('role', 'phone')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Platform Role', {'fields': ('role', 'phone')}),
    )

@admin.register(CandidateProfile)
class CandidateProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'preferred_role', 'preferred_location', 'experience_years', 'updated_at')
    search_fields = ('user__username', 'user__email', 'skills', 'preferred_role', 'preferred_location')

@admin.register(RecruiterProfile)
class RecruiterProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'company_name', 'designation', 'company_website')
    search_fields = ('company_name', 'user__username', 'user__email')

@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ('title', 'company', 'category', 'location', 'salary_range', 'is_active', 'created_at')
    list_filter = ('category', 'location', 'is_active', 'employment_type')
    search_fields = ('title', 'company', 'required_skills', 'description')

@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = ('job', 'candidate', 'status', 'match_score_snapshot', 'applied_at')
    list_filter = ('status', 'applied_at')
    search_fields = ('job__title', 'candidate__username', 'job__company')

@admin.register(SavedJob)
class SavedJobAdmin(admin.ModelAdmin):
    list_display = ('user', 'job', 'saved_at')
    search_fields = ('user__username', 'job__title')

@admin.register(AIInteraction)
class AIInteractionAdmin(admin.ModelAdmin):
    list_display = ('user', 'interaction_type', 'job', 'is_fallback', 'created_at')
    list_filter = ('interaction_type', 'is_fallback', 'created_at')
    search_fields = ('user__username', 'job__title')
