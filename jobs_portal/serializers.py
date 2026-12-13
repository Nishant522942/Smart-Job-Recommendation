from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import CandidateProfile, RecruiterProfile, Job, JobApplication, SavedJob, AIInteraction

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'role', 'phone']
        read_only_fields = ['id']


class CandidateProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    completion_percentage = serializers.SerializerMethodField()

    class Meta:
        model = CandidateProfile
        fields = [
            'id', 'user', 'skills', 'education', 'experience_years',
            'preferred_role', 'preferred_location', 'expected_salary',
            'bio', 'projects', 'completion_percentage', 'created_at', 'updated_at'
        ]

    def get_completion_percentage(self, obj):
        return obj.calculate_completion_pct()


class RecruiterProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = RecruiterProfile
        fields = ['id', 'user', 'company_name', 'company_website', 'designation', 'company_description']


class JobSerializer(serializers.ModelSerializer):
    recruiter_username = serializers.ReadOnlyField(source='recruiter.username')
    applications_count = serializers.SerializerMethodField()

    class Meta:
        model = Job
        fields = [
            'id', 'recruiter', 'recruiter_username', 'title', 'company',
            'category', 'location', 'salary_range', 'experience_required',
            'employment_type', 'required_skills', 'preferred_skills',
            'description', 'is_active', 'application_deadline', 'created_at',
            'updated_at', 'applications_count'
        ]
        read_only_fields = ['id', 'recruiter', 'created_at', 'updated_at', 'applications_count']

    def get_applications_count(self, obj):
        return obj.applications.count()


class JobApplicationSerializer(serializers.ModelSerializer):
    candidate = UserSerializer(read_only=True)
    job_title = serializers.ReadOnlyField(source='job.title')
    job_company = serializers.ReadOnlyField(source='job.company')

    class Meta:
        model = JobApplication
        fields = [
            'id', 'job', 'job_title', 'job_company', 'candidate',
            'status', 'cover_letter', 'match_score_snapshot',
            'applied_at', 'updated_at'
        ]
        read_only_fields = ['id', 'applied_at', 'updated_at', 'match_score_snapshot']


class SavedJobSerializer(serializers.ModelSerializer):
    job = JobSerializer(read_only=True)

    class Meta:
        model = SavedJob
        fields = ['id', 'job', 'saved_at']
        read_only_fields = ['id', 'saved_at']


class AIInteractionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AIInteraction
        fields = ['id', 'interaction_type', 'job', 'response_payload', 'is_fallback', 'created_at']
        read_only_fields = ['id', 'created_at']
