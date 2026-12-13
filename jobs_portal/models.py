from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import FileExtensionValidator


class CustomUser(AbstractUser):
    ROLE_CHOICES = (
        ('candidate', 'Candidate / Job Seeker'),
        ('recruiter', 'Recruiter / Employer'),
        ('admin', 'Administrator'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='candidate')
    phone = models.CharField(max_length=20, blank=True, default='')

    def is_candidate(self):
        return self.role == 'candidate'

    def is_recruiter(self):
        return self.role == 'recruiter'

    def is_platform_admin(self):
        return self.role == 'admin' or self.is_superuser

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"


class CandidateProfile(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='candidate_profile')
    skills = models.TextField(
        help_text="Comma-separated list of technical skills (e.g. Python, SQL, React, Docker)",
        default=""
    )
    education = models.CharField(max_length=255, blank=True, default="")
    experience_years = models.FloatField(default=0.0)
    preferred_role = models.CharField(max_length=150, blank=True, default="")
    preferred_location = models.CharField(max_length=150, blank=True, default="")
    expected_salary = models.CharField(max_length=100, blank=True, default="")
    bio = models.TextField(blank=True, default="")
    projects = models.TextField(blank=True, default="", help_text="Summary of notable academic or personal projects")
    resume_file = models.FileField(
        upload_to='resumes/',
        blank=True,
        null=True,
        validators=[FileExtensionValidator(allowed_extensions=['pdf'])],
        help_text="Upload your resume in PDF format (max 5MB)"
    )
    resume_extracted_text = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def get_skills_list(self):
        if not self.skills:
            return []
        import re
        parts = re.split(r"[,;|/]+", self.skills)
        return [p.strip() for p in parts if p.strip()]

    def calculate_completion_pct(self):
        fields = [
            bool(self.user.first_name or self.user.last_name),
            bool(self.skills),
            bool(self.education),
            bool(self.preferred_role),
            bool(self.preferred_location),
            bool(self.bio),
            bool(self.resume_file or self.resume_extracted_text)
        ]
        return int((sum(fields) / len(fields)) * 100)

    def to_engine_dict(self):
        """Converts profile into the dict format expected by the recommendation engine."""
        return {
            "name": f"{self.user.first_name} {self.user.last_name}".strip() or self.user.username,
            "email": self.user.email,
            "skills": self.skills,
            "education": self.education,
            "experience_years": self.experience_years,
            "preferred_role": self.preferred_role,
            "preferred_location": self.preferred_location,
            "expected_salary": self.expected_salary,
            "bio": f"{self.bio} {self.projects}".strip()
        }

    def __str__(self):
        return f"Profile of {self.user.username}"


class RecruiterProfile(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='recruiter_profile')
    company_name = models.CharField(max_length=200, default="")
    company_website = models.URLField(blank=True, default="")
    designation = models.CharField(max_length=150, blank=True, default="Hiring Manager")
    company_description = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.company_name} ({self.user.username})"


class Job(models.Model):
    EMPLOYMENT_TYPES = (
        ('Full-Time', 'Full-Time'),
        ('Internship', 'Internship'),
        ('Part-Time', 'Part-Time'),
        ('Contract', 'Contract'),
    )

    recruiter = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='posted_jobs',
        help_text="The recruiter who posted this opportunity"
    )
    title = models.CharField(max_length=200)
    company = models.CharField(max_length=200)
    category = models.CharField(
        max_length=100,
        default="Software Engineering",
        help_text="Domain (e.g. AI / ML, Software Engineering, Data Science, Cloud & DevOps, etc.)"
    )
    location = models.CharField(max_length=150, default="Remote", help_text="City or 'Remote'")
    salary_range = models.CharField(max_length=100, blank=True, default="Competitive")
    experience_required = models.CharField(max_length=100, default="0-2 years")
    employment_type = models.CharField(max_length=50, choices=EMPLOYMENT_TYPES, default='Full-Time')
    required_skills = models.TextField(help_text="Mandatory comma-separated skills")
    preferred_skills = models.TextField(blank=True, default="", help_text="Optional bonus skills")
    description = models.TextField()
    is_active = models.BooleanField(default=True)
    application_deadline = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def to_engine_dict(self):
        """Converts Job model instance into the dict format expected by recommendation_service.py"""
        return {
            "id": self.id,
            "title": self.title,
            "company": self.company,
            "category": self.category,
            "location": self.location,
            "salary_range": self.salary_range,
            "experience_required": self.experience_required,
            "employment_type": self.employment_type,
            "required_skills": self.required_skills,
            "preferred_skills": self.preferred_skills,
            "description": self.description,
            "is_active": self.is_active,
            "created_at": self.created_at.strftime("%Y-%m-%d") if self.created_at else ""
        }

    def __str__(self):
        return f"{self.title} at {self.company}"


class JobApplication(models.Model):
    STATUS_CHOICES = (
        ('applied', 'Applied'),
        ('under_review', 'Under Review'),
        ('shortlisted', 'Shortlisted'),
        ('interview', 'Interview'),
        ('rejected', 'Rejected'),
        ('selected', 'Selected'),
        ('withdrawn', 'Withdrawn'),
    )

    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='applications')
    candidate = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='job_applications')
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='applied')
    cover_letter = models.TextField(blank=True, default="")
    match_score_snapshot = models.FloatField(default=0.0, help_text="Algorithmic match score at time of application")
    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-applied_at']
        constraints = [
            models.UniqueConstraint(fields=['job', 'candidate'], name='unique_candidate_job_application')
        ]

    def __str__(self):
        return f"{self.candidate.username} applied to {self.job.title} [{self.status}]"


class SavedJob(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='saved_jobs')
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='saved_instances')
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-saved_at']
        constraints = [
            models.UniqueConstraint(fields=['user', 'job'], name='unique_user_saved_job')
        ]

    def __str__(self):
        return f"{self.user.username} saved {self.job.title}"


class AIInteraction(models.Model):
    INTERACTION_TYPES = (
        ('explain_match', 'Explain Job Match'),
        ('resume_summary', 'Resume Summary'),
        ('interview_prep', 'Interview Preparation'),
        ('learning_path', 'Learning Path Roadmap'),
        ('copilot_chat', 'AI Career Copilot Chat'),
        ('evaluate_answer', 'Interview Answer Evaluation'),
        ('resume_edit', 'Resume STAR Optimization'),
    )

    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='ai_interactions')
    job = models.ForeignKey(Job, on_delete=models.SET_NULL, null=True, blank=True, related_name='ai_interactions')
    interaction_type = models.CharField(max_length=50, choices=INTERACTION_TYPES)
    input_hash = models.CharField(max_length=64, db_index=True)
    response_payload = models.JSONField(default=dict)
    is_fallback = models.BooleanField(default=False, help_text="True if generated by fallback rule engine")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_interaction_type_display()} for {self.user.username}"
