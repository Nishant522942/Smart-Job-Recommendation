import os
import hashlib
import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.http import JsonResponse, HttpResponseForbidden, Http404
from django.views.decorators.http import require_POST
from django.db.models import Q, Count

from .models import CustomUser, CandidateProfile, RecruiterProfile, Job, JobApplication, SavedJob, AIInteraction
from .forms import (
    CandidateRegisterForm, RecruiterRegisterForm, CandidateProfileForm,
    RecruiterProfileForm, JobForm, JobApplicationForm, ResumeUploadForm
)
from services.recommendation_service import (
    rank_jobs_for_candidate, evaluate_job_match, rank_applicants_for_job
)
from services import gemini_service, resume_service


# =====================================================================
# ROLE ACCESS DECORATORS
# =====================================================================

def candidate_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if not (request.user.is_candidate() or request.user.is_superuser):
            messages.error(request, "Access restricted to Job Seeker / Candidate accounts.")
            return redirect('dashboard_redirect')
        return view_func(request, *args, **kwargs)
    return wrapper


def recruiter_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if not (request.user.is_recruiter() or request.user.is_superuser):
            messages.error(request, "Access restricted to Recruiter / Employer accounts.")
            return redirect('dashboard_redirect')
        return view_func(request, *args, **kwargs)
    return wrapper


# =====================================================================
# AUTHENTICATION VIEWS
# =====================================================================

def home(request):
    """Public landing page highlighting the AI recommendation engine."""
    featured_jobs = Job.objects.filter(is_active=True).order_by('-created_at')[:6]
    total_jobs = Job.objects.filter(is_active=True).count()
    total_candidates = CandidateProfile.objects.count()
    categories = Job.objects.filter(is_active=True).values_list('category', flat=True).distinct()

    return render(request, 'jobs/home.html', {
        'featured_jobs': featured_jobs,
        'total_jobs': total_jobs,
        'total_candidates': total_candidates,
        'categories': [c for c in categories if c][:8],
    })


def login_view(request):
    """Unified login supporting both Candidates and Recruiters."""
    if request.user.is_authenticated:
        return redirect('dashboard_redirect')

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Welcome back, {user.first_name or user.username}!")
            return redirect('dashboard_redirect')
        else:
            messages.error(request, "Invalid username or password. Please try again.")
    else:
        form = AuthenticationForm()

    return render(request, 'auth/login.html', {'form': form})


def logout_view(request):
    """Logs out user and redirects to home."""
    logout(request)
    messages.info(request, "You have been logged out successfully.")
    return redirect('home')


def candidate_register(request):
    """Candidate self-service registration."""
    if request.user.is_authenticated:
        return redirect('dashboard_redirect')

    if request.method == 'POST':
        form = CandidateRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Candidate account registered successfully! Let's complete your profile.")
            return redirect('candidate_profile')
        else:
            messages.error(request, "Please resolve the registration errors below.")
    else:
        form = CandidateRegisterForm()

    return render(request, 'auth/register_candidate.html', {'form': form})


def recruiter_register(request):
    """Recruiter self-service registration."""
    if request.user.is_authenticated:
        return redirect('dashboard_redirect')

    if request.method == 'POST':
        form = RecruiterRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Recruiter account registered! You can now publish job opportunities.")
            return redirect('recruiter_dashboard')
        else:
            messages.error(request, "Please resolve the registration errors below.")
    else:
        form = RecruiterRegisterForm()

    return render(request, 'auth/register_recruiter.html', {'form': form})


@login_required
def dashboard_redirect(request):
    """Directs logged-in users to their appropriate role-based dashboard."""
    if request.user.is_recruiter():
        return redirect('recruiter_dashboard')
    elif request.user.is_candidate():
        return redirect('candidate_dashboard')
    elif request.user.is_superuser:
        return redirect('recruiter_dashboard')
    return redirect('home')


# =====================================================================
# PUBLIC & DISCOVERY VIEWS
# =====================================================================

def job_list(request):
    """Job search & multi-criteria filtering."""
    query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    location = request.GET.get('location', '').strip()
    emp_type = request.GET.get('type', '').strip()
    sort_by = request.GET.get('sort', 'newest')

    jobs = Job.objects.filter(is_active=True)

    if query:
        jobs = jobs.filter(
            Q(title__icontains=query) |
            Q(company__icontains=query) |
            Q(required_skills__icontains=query) |
            Q(description__icontains=query)
        )
    if category:
        jobs = jobs.filter(category__iexact=category)
    if location:
        if location.lower() == 'remote':
            jobs = jobs.filter(location__icontains='remote')
        else:
            jobs = jobs.filter(location__icontains=location)
    if emp_type:
        jobs = jobs.filter(employment_type=emp_type)

    if sort_by == 'oldest':
        jobs = jobs.order_by('created_at')
    else:
        jobs = jobs.order_by('-created_at')

    # If logged in as candidate, calculate match scores for display
    candidate_profile = None
    saved_job_ids = set()
    applied_job_ids = set()

    if request.user.is_authenticated and request.user.is_candidate():
        if hasattr(request.user, 'candidate_profile'):
            candidate_profile = request.user.candidate_profile
            saved_job_ids = set(SavedJob.objects.filter(user=request.user).values_list('job_id', flat=True))
            applied_job_ids = set(JobApplication.objects.filter(candidate=request.user).values_list('job_id', flat=True))

    paginator = Paginator(jobs, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Scored job cards if candidate
    annotated_jobs = []
    for j in page_obj:
        score_info = None
        if candidate_profile:
            score_info = evaluate_job_match(candidate_profile, j)
        annotated_jobs.append({
            'job': j,
            'is_saved': j.id in saved_job_ids,
            'has_applied': j.id in applied_job_ids,
            'score_info': score_info
        })

    all_categories = Job.objects.filter(is_active=True).values_list('category', flat=True).distinct()
    all_locations = Job.objects.filter(is_active=True).values_list('location', flat=True).distinct()

    return render(request, 'jobs/job_list.html', {
        'annotated_jobs': annotated_jobs,
        'page_obj': page_obj,
        'categories': [c for c in all_categories if c],
        'locations': [l for l in all_locations if l],
        'selected_q': query,
        'selected_cat': category,
        'selected_loc': location,
        'selected_type': emp_type,
        'selected_sort': sort_by,
    })


def job_detail(request, job_id):
    """Detailed view for a specific job opening with ML explainability metrics."""
    job = get_object_or_404(Job, id=job_id)

    # Restrict inactive jobs to the owner or staff
    if not job.is_active:
        if not (request.user.is_authenticated and (job.recruiter == request.user or request.user.is_staff)):
            messages.warning(request, "This job listing is currently closed or inactive.")
            return redirect('job_list')

    score_info = None
    is_saved = False
    has_applied = False
    existing_application = None

    if request.user.is_authenticated and request.user.is_candidate():
        if hasattr(request.user, 'candidate_profile'):
            score_info = evaluate_job_match(request.user.candidate_profile, job)
        is_saved = SavedJob.objects.filter(user=request.user, job=job).exists()
        existing_application = JobApplication.objects.filter(candidate=request.user, job=job).first()
        has_applied = existing_application is not None

    application_form = JobApplicationForm()

    return render(request, 'jobs/job_detail.html', {
        'job': job,
        'score_info': score_info,
        'is_saved': is_saved,
        'has_applied': has_applied,
        'existing_application': existing_application,
        'application_form': application_form,
    })


# =====================================================================
# CANDIDATE VIEWS
# =====================================================================

@login_required
@candidate_required
def candidate_dashboard(request):
    """Candidate overview dashboard with recommendations, applications, and quick stats."""
    profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
    
    # Active jobs
    active_jobs = Job.objects.filter(is_active=True)
    all_recommendations = rank_jobs_for_candidate(profile, list(active_jobs))

    # Saved & Applied sets
    saved_ids = set(SavedJob.objects.filter(user=request.user).values_list('job_id', flat=True))
    applied_ids = set(JobApplication.objects.filter(candidate=request.user).values_list('job_id', flat=True))

    # Annotate top 5 recommendations
    top_recommendations = []
    for r in all_recommendations[:6]:
        r['is_saved'] = r['job']['id'] in saved_ids
        r['has_applied'] = r['job']['id'] in applied_ids
        top_recommendations.append(r)

    # Recent applications
    recent_applications = JobApplication.objects.filter(candidate=request.user).order_by('-applied_at')[:5]
    saved_jobs = SavedJob.objects.filter(user=request.user).select_related('job')[:5]

    return render(request, 'candidate/dashboard.html', {
        'profile': profile,
        'completion_pct': profile.calculate_completion_pct(),
        'top_recommendations': top_recommendations,
        'recent_applications': recent_applications,
        'saved_jobs': saved_jobs,
        'total_applied': JobApplication.objects.filter(candidate=request.user).count(),
        'total_saved': SavedJob.objects.filter(user=request.user).count(),
    })


@login_required
@candidate_required
def candidate_profile_view(request):
    """Candidate profile editor with one-click presets and quick-add skills."""
    profile, _ = CandidateProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        form = CandidateProfileForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile was updated successfully! Recommendations have been recalculated.")
            return redirect('candidate_profile')
        else:
            messages.error(request, "Please check the profile fields for errors.")
    else:
        form = CandidateProfileForm(instance=profile)

    return render(request, 'candidate/profile.html', {
        'form': form,
        'profile': profile,
        'completion_pct': profile.calculate_completion_pct(),
    })


@login_required
@candidate_required
def candidate_recommendations_view(request):
    """Dedicated recommendations feed with dynamic weight sliders and min-fit filter."""
    profile, _ = CandidateProfile.objects.get_or_create(user=request.user)

    # Parse dynamic weights from GET parameters if specified (viva live tuning)
    try:
        w_skills = float(request.GET.get('w_skills', 0.50))
        w_cosine = float(request.GET.get('w_cosine', 0.35))
        w_loc = float(request.GET.get('w_loc', 0.15))
        total_w = w_skills + w_cosine + w_loc
        if total_w > 0:
            weights = {
                "skills": w_skills / total_w,
                "cosine": w_cosine / total_w,
                "location": w_loc / total_w
            }
        else:
            weights = {"skills": 0.50, "cosine": 0.35, "location": 0.15}
    except (ValueError, TypeError):
        weights = {"skills": 0.50, "cosine": 0.35, "location": 0.15}

    min_fit = float(request.GET.get('min_fit', 0.0))
    limit = request.GET.get('limit', 'all')

    active_jobs = Job.objects.filter(is_active=True)
    all_recommendations = rank_jobs_for_candidate(profile, list(active_jobs), weights)

    # Filter by minimum match fit
    filtered = [r for r in all_recommendations if r['match_score'] >= min_fit]

    if limit == '5':
        filtered = filtered[:5]
    elif limit == '10':
        filtered = filtered[:10]
    elif limit == '20':
        filtered = filtered[:20]

    saved_ids = set(SavedJob.objects.filter(user=request.user).values_list('job_id', flat=True))
    applied_ids = set(JobApplication.objects.filter(candidate=request.user).values_list('job_id', flat=True))

    for r in filtered:
        r['is_saved'] = r['job']['id'] in saved_ids
        r['has_applied'] = r['job']['id'] in applied_ids

    return render(request, 'candidate/recommendations.html', {
        'recommendations': filtered,
        'profile': profile,
        'min_fit': int(min_fit),
        'limit': limit,
        'weights': {
            'skills': int(weights['skills'] * 100),
            'cosine': int(weights['cosine'] * 100),
            'location': int(weights['location'] * 100),
        }
    })


@login_required
@candidate_required
def candidate_applications_view(request):
    """View application pipeline and track statuses."""
    status_filter = request.GET.get('status', '').strip()
    apps = JobApplication.objects.filter(candidate=request.user).select_related('job')

    if status_filter:
        apps = apps.filter(status=status_filter)

    return render(request, 'candidate/applications.html', {
        'applications': apps,
        'status_filter': status_filter,
    })


@login_required
@candidate_required
@require_POST
def apply_to_job(request, job_id):
    """Submits a job application with duplicate prevention and score snapshot."""
    job = get_object_or_404(Job, id=job_id, is_active=True)
    profile, _ = CandidateProfile.objects.get_or_create(user=request.user)

    if JobApplication.objects.filter(candidate=request.user, job=job).exists():
        messages.warning(request, f"You have already applied for '{job.title}' at {job.company}.")
        return redirect('job_detail', job_id=job.id)

    cover_letter = request.POST.get('cover_letter', '').strip()
    score_data = evaluate_job_match(profile, job)

    JobApplication.objects.create(
        job=job,
        candidate=request.user,
        status='applied',
        cover_letter=cover_letter,
        match_score_snapshot=score_data.get('match_score', 0.0)
    )

    messages.success(request, f"Application submitted successfully for '{job.title}' at {job.company}!")
    return redirect('candidate_applications')


@login_required
@candidate_required
@require_POST
def withdraw_application(request, application_id):
    """Allows candidate to withdraw an active application."""
    application = get_object_or_404(JobApplication, id=application_id, candidate=request.user)
    if application.status in ['rejected', 'selected']:
        messages.error(request, f"Applications with status '{application.get_status_display()}' cannot be withdrawn.")
    else:
        application.status = 'withdrawn'
        application.save()
        messages.info(request, f"Application for '{application.job.title}' has been withdrawn.")
    return redirect('candidate_applications')


@login_required
@candidate_required
@require_POST
def toggle_save_job(request, job_id):
    """Saves or unsaves a job for later review."""
    job = get_object_or_404(Job, id=job_id)
    saved_obj = SavedJob.objects.filter(user=request.user, job=job).first()

    is_ajax = request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.GET.get('format') == 'json'

    if saved_obj:
        saved_obj.delete()
        saved = False
        msg = f"Removed '{job.title}' from your saved jobs."
    else:
        SavedJob.objects.create(user=request.user, job=job)
        saved = True
        msg = f"Saved '{job.title}' to your bookmarks."

    if is_ajax:
        return JsonResponse({'status': 'ok', 'saved': saved, 'message': msg})

    messages.success(request, msg)
    return redirect(request.META.get('HTTP_REFERER', 'candidate_dashboard'))


@login_required
@candidate_required
def candidate_saved_jobs_view(request):
    """View all bookmarked / saved jobs."""
    saved_jobs = SavedJob.objects.filter(user=request.user).select_related('job')
    profile = request.user.candidate_profile

    annotated = []
    for s in saved_jobs:
        score_info = evaluate_job_match(profile, s.job)
        has_applied = JobApplication.objects.filter(candidate=request.user, job=s.job).exists()
        annotated.append({
            'saved_entry': s,
            'job': s.job,
            'score_info': score_info,
            'has_applied': has_applied
        })

    return render(request, 'candidate/saved_jobs.html', {'saved_jobs': annotated})


# =====================================================================
# AI FEATURE 1: EXPLAIN JOB RECOMMENDATION
# =====================================================================

@login_required
@candidate_required
def explain_job_recommendation(request, job_id):
    """Calculates algorithmic score and provides structured AI explanation."""
    job = get_object_or_404(Job, id=job_id)
    profile = request.user.candidate_profile

    score_data = evaluate_job_match(profile, job)
    cand_dict = profile.to_engine_dict()
    job_dict = job.to_engine_dict()

    # Generate input hash for caching
    context_str = f"{cand_dict['skills']}-{job_dict['required_skills']}-{job_dict['title']}"
    input_hash = hashlib.md5(context_str.encode('utf-8')).hexdigest()

    cached_interaction = AIInteraction.objects.filter(
        user=request.user, job=job, interaction_type='explain_match', input_hash=input_hash
    ).first()

    if cached_interaction:
        explanation_data = cached_interaction.response_payload
    else:
        explanation_data = gemini_service.explain_job_match(cand_dict, job_dict, score_data)
        AIInteraction.objects.create(
            user=request.user,
            job=job,
            interaction_type='explain_match',
            input_hash=input_hash,
            response_payload=explanation_data,
            is_fallback=explanation_data.get('is_fallback', False)
        )

    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.GET.get('format') == 'json':
        return JsonResponse({
            'score_data': score_data,
            'ai_explanation': explanation_data
        })

    return render(request, 'candidate/explain_match.html', {
        'job': job,
        'score_data': score_data,
        'explanation': explanation_data,
    })


# =====================================================================
# AI FEATURE 2: RESUME PROCESSING & SUMMARIZATION
# =====================================================================

@login_required
@candidate_required
def candidate_resume_view(request):
    """Uploads PDF resume, extracts text via PyMuPDF, and generates AI summary."""
    profile = request.user.candidate_profile
    summary_data = None
    extracted_text = profile.resume_extracted_text

    if request.method == 'POST':
        # Check if user requested AI summarization on existing text
        if 'action_summarize' in request.POST:
            if not extracted_text:
                messages.error(request, "Please upload a PDF resume first to extract text.")
            else:
                summary_data = gemini_service.summarize_resume(extracted_text, request.user.get_full_name())
                # Cache interaction
                input_hash = hashlib.md5(extracted_text[:500].encode('utf-8')).hexdigest()
                AIInteraction.objects.create(
                    user=request.user,
                    interaction_type='resume_summary',
                    input_hash=input_hash,
                    response_payload=summary_data,
                    is_fallback=summary_data.get('is_fallback', False)
                )
                messages.success(request, "Resume summary generated! Review the extracted skills below.")

        # Check if user wants to sync extracted skills into their profile
        elif 'action_sync_skills' in request.POST:
            skills_to_add = request.POST.get('skills_to_add', '')
            if skills_to_add:
                current_skills = profile.get_skills_list()
                new_skills = [s.strip() for s in skills_to_add.split(',') if s.strip()]
                merged = list(dict.fromkeys(current_skills + new_skills))
                profile.skills = ", ".join(merged)
                profile.save()
                messages.success(request, f"Updated your profile with {len(new_skills)} skills from your resume!")
                return redirect('candidate_profile')

        # Check if user wants to delete their stored resume
        elif 'action_delete_resume' in request.POST:
            if profile.resume_file:
                profile.resume_file.delete(save=False)
            profile.resume_extracted_text = ""
            profile.save()
            messages.info(request, "Your uploaded resume and extracted text have been deleted.")
            return redirect('candidate_resume')

        # New file upload
        else:
            form = ResumeUploadForm(request.POST, request.FILES)
            if form.is_valid():
                uploaded_file = request.FILES['resume_file']
                val_res = resume_service.validate_pdf_resume(uploaded_file)
                if not val_res['valid']:
                    messages.error(request, val_res['error'])
                else:
                    ext_res = resume_service.extract_text_from_pdf(uploaded_file)
                    if not ext_res['success']:
                        messages.error(request, ext_res['error'])
                    else:
                        profile.resume_file = uploaded_file
                        profile.resume_extracted_text = ext_res['text']
                        profile.save()
                        extracted_text = ext_res['text']
                        messages.success(request, f"Resume successfully parsed! Extracted {len(ext_res['text'].split())} words across {ext_res.get('page_count', 1)} page(s).")
                        return redirect('candidate_resume')
    else:
        form = ResumeUploadForm()

    # Look up last cached summary if present
    last_summary = AIInteraction.objects.filter(user=request.user, interaction_type='resume_summary').first()
    if last_summary and not summary_data:
        summary_data = last_summary.response_payload

    return render(request, 'candidate/resume.html', {
        'form': form if 'form' in locals() else ResumeUploadForm(),
        'profile': profile,
        'extracted_text': extracted_text,
        'summary_data': summary_data,
    })


# =====================================================================
# AI FEATURE 3: PERSONALIZED INTERVIEW PREPARATION
# =====================================================================

@login_required
@candidate_required
def candidate_interview_prep_view(request):
    """Generates tailored interview questions and answer outlines for a target job."""
    profile = request.user.candidate_profile
    job_id = request.GET.get('job_id') or request.POST.get('job_id')
    selected_job = None
    interview_data = None

    available_jobs = Job.objects.filter(is_active=True).order_by('title')

    if job_id:
        selected_job = get_object_or_404(Job, id=job_id)

        # Check cache or generate
        cand_dict = profile.to_engine_dict()
        job_dict = selected_job.to_engine_dict()
        input_hash = hashlib.md5(f"{profile.skills}-{selected_job.title}-{selected_job.required_skills}".encode('utf-8')).hexdigest()

        cached_prep = AIInteraction.objects.filter(
            user=request.user, job=selected_job, interaction_type='interview_prep', input_hash=input_hash
        ).first()

        if cached_prep:
            interview_data = cached_prep.response_payload
        else:
            interview_data = gemini_service.generate_interview_prep(cand_dict, job_dict)
            AIInteraction.objects.create(
                user=request.user,
                job=selected_job,
                interaction_type='interview_prep',
                input_hash=input_hash,
                response_payload=interview_data,
                is_fallback=interview_data.get('is_fallback', False)
            )

    return render(request, 'candidate/interview_prep.html', {
        'available_jobs': available_jobs,
        'selected_job': selected_job,
        'interview_data': interview_data,
        'profile': profile,
    })


# =====================================================================
# AI FEATURE 4: PERSONALIZED LEARNING PATH
# =====================================================================

@login_required
@candidate_required
def candidate_learning_path_view(request):
    """Generates a step-by-step roadmap with portfolio projects for missing skills."""
    profile = request.user.candidate_profile
    job_id = request.GET.get('job_id') or request.POST.get('job_id')
    selected_job = None
    roadmap_data = None
    missing_skills = []

    available_jobs = Job.objects.filter(is_active=True).order_by('title')

    if job_id:
        selected_job = get_object_or_404(Job, id=job_id)
        score_data = evaluate_job_match(profile, selected_job)
        missing_skills = score_data.get('missing_skills', [])

        cand_dict = profile.to_engine_dict()
        job_dict = selected_job.to_engine_dict()
        input_hash = hashlib.md5(f"{profile.skills}-{selected_job.title}-{','.join(missing_skills)}".encode('utf-8')).hexdigest()

        cached_path = AIInteraction.objects.filter(
            user=request.user, job=selected_job, interaction_type='learning_path', input_hash=input_hash
        ).first()

        if cached_path:
            roadmap_data = cached_path.response_payload
        else:
            roadmap_data = gemini_service.generate_learning_path(cand_dict, job_dict, missing_skills)
            AIInteraction.objects.create(
                user=request.user,
                job=selected_job,
                interaction_type='learning_path',
                input_hash=input_hash,
                response_payload=roadmap_data,
                is_fallback=roadmap_data.get('is_fallback', False)
            )

    return render(request, 'candidate/learning_path.html', {
        'available_jobs': available_jobs,
        'selected_job': selected_job,
        'missing_skills': missing_skills,
        'roadmap_data': roadmap_data,
        'profile': profile,
    })


# =====================================================================
# RECRUITER VIEWS
# =====================================================================

@login_required
@recruiter_required
def recruiter_dashboard(request):
    """Recruiter recruitment management and analytics portal."""
    recruiter_profile, _ = RecruiterProfile.objects.get_or_create(user=request.user)

    my_jobs = Job.objects.filter(recruiter=request.user)
    total_jobs = my_jobs.count()
    active_jobs = my_jobs.filter(is_active=True).count()

    my_job_ids = list(my_jobs.values_list('id', flat=True))
    total_applications = JobApplication.objects.filter(job_id__in=my_job_ids).count()
    shortlisted_count = JobApplication.objects.filter(job_id__in=my_job_ids, status='shortlisted').count()
    selected_count = JobApplication.objects.filter(job_id__in=my_job_ids, status='selected').count()

    recent_applicants = JobApplication.objects.filter(job_id__in=my_job_ids).select_related('candidate', 'job').order_by('-applied_at')[:8]

    return render(request, 'recruiter/dashboard.html', {
        'profile': recruiter_profile,
        'total_jobs': total_jobs,
        'active_jobs': active_jobs,
        'total_applications': total_applications,
        'shortlisted_count': shortlisted_count,
        'selected_count': selected_count,
        'recent_applicants': recent_applicants,
        'jobs': my_jobs[:5],
    })


@login_required
@recruiter_required
def recruiter_jobs_list(request):
    """View and manage all jobs posted by the recruiter."""
    my_jobs = Job.objects.filter(recruiter=request.user).annotate(app_count=Count('applications')).order_by('-created_at')
    return render(request, 'recruiter/job_list.html', {'jobs': my_jobs})


@login_required
@recruiter_required
def recruiter_job_create(request):
    """Post a new job opening."""
    if request.method == 'POST':
        form = JobForm(request.POST)
        if form.is_valid():
            job = form.save(commit=False)
            job.recruiter = request.user
            job.save()
            messages.success(request, f"Job listing '{job.title}' posted successfully!")
            return redirect('recruiter_jobs')
    else:
        # Pre-fill company if known
        initial_data = {}
        if hasattr(request.user, 'recruiter_profile') and request.user.recruiter_profile.company_name:
            initial_data['company'] = request.user.recruiter_profile.company_name
        form = JobForm(initial=initial_data)

    return render(request, 'recruiter/job_form.html', {'form': form, 'title': 'Post New Job Listing'})


@login_required
@recruiter_required
def recruiter_job_edit(request, job_id):
    """Edit an existing job listing owned by the recruiter."""
    job = get_object_or_404(Job, id=job_id)
    if job.recruiter != request.user and not request.user.is_superuser:
        return HttpResponseForbidden("You do not have permission to edit another recruiter's job listing.")

    if request.method == 'POST':
        form = JobForm(request.POST, instance=job)
        if form.is_valid():
            form.save()
            messages.success(request, f"Job listing '{job.title}' updated successfully!")
            return redirect('recruiter_jobs')
    else:
        form = JobForm(instance=job)

    return render(request, 'recruiter/job_form.html', {'form': form, 'title': f'Edit Job: {job.title}', 'job': job})


@login_required
@recruiter_required
@require_POST
def recruiter_job_toggle(request, job_id):
    """Toggles job status between active and closed."""
    job = get_object_or_404(Job, id=job_id)
    if job.recruiter != request.user and not request.user.is_superuser:
        return HttpResponseForbidden("You do not have permission to modify this listing.")

    job.is_active = not job.is_active
    job.save()
    status_str = "published / active" if job.is_active else "closed / inactive"
    messages.info(request, f"Job '{job.title}' is now {status_str}.")
    return redirect('recruiter_jobs')


@login_required
@recruiter_required
@require_POST
def recruiter_job_delete(request, job_id):
    """Deletes a job listing owned by the recruiter."""
    job = get_object_or_404(Job, id=job_id)
    if job.recruiter != request.user and not request.user.is_superuser:
        return HttpResponseForbidden("You do not have permission to delete this listing.")

    title = job.title
    job.delete()
    messages.success(request, f"Job '{title}' has been deleted.")
    return redirect('recruiter_jobs')


@login_required
@recruiter_required
def recruiter_applicants_view(request):
    """
    Candidate Ranking & Screening:
    Displays applicants for the recruiter's jobs, ranked by algorithmic compatibility.
    Allows changing application statuses.
    """
    my_jobs = Job.objects.filter(recruiter=request.user)
    job_id = request.GET.get('job_id')
    status_filter = request.GET.get('status', '').strip()

    applications = JobApplication.objects.filter(job__recruiter=request.user).select_related('candidate', 'job', 'candidate__candidate_profile')

    selected_job = None
    if job_id:
        selected_job = get_object_or_404(Job, id=job_id, recruiter=request.user)
        applications = applications.filter(job=selected_job)

    if status_filter:
        applications = applications.filter(status=status_filter)

    # Compute live match scores for applicants using recommendation engine
    scored_applicants = []
    for app in applications:
        cand_profile = getattr(app.candidate, 'candidate_profile', None)
        score_data = {}
        if cand_profile:
            score_data = evaluate_job_match(cand_profile, app.job)
        else:
            score_data = {
                'match_score': app.match_score_snapshot or 0.0,
                'matched_skills': [],
                'missing_skills': [],
                'explanation': 'Profile not completed'
            }

        scored_applicants.append({
            'application': app,
            'candidate': app.candidate,
            'candidate_profile': cand_profile,
            'job': app.job,
            'score_data': score_data,
            'score': score_data.get('match_score', 0.0)
        })

    # Sort descending by match score
    scored_applicants.sort(key=lambda item: item['score'], reverse=True)

    return render(request, 'recruiter/applicants.html', {
        'my_jobs': my_jobs,
        'selected_job': selected_job,
        'selected_job_id': int(job_id) if job_id else None,
        'status_filter': status_filter,
        'scored_applicants': scored_applicants,
        'status_choices': JobApplication.STATUS_CHOICES,
    })


@login_required
@recruiter_required
@require_POST
def update_application_status(request, application_id):
    """Updates candidate application status (Shortlisted, Interview, Rejected, Selected)."""
    application = get_object_or_404(JobApplication, id=application_id)
    if application.job.recruiter != request.user and not request.user.is_superuser:
        return HttpResponseForbidden("You cannot update applications for jobs you do not own.")

    new_status = request.POST.get('status')
    valid_statuses = [k for k, v in JobApplication.STATUS_CHOICES]
    if new_status in valid_statuses:
        application.status = new_status
        application.save()
        messages.success(request, f"Updated application status for {application.candidate.get_full_name() or application.candidate.username} to '{application.get_status_display()}'.")
    else:
        messages.error(request, "Invalid application status specified.")

    return redirect(request.META.get('HTTP_REFERER', 'recruiter_applicants'))


# =====================================================================
# AI FEATURE 5 & 6: AI CAREER COPILOT, MOCK INTERVIEW & RESUME REWRITER
# =====================================================================

@login_required
@candidate_required
def candidate_copilot_view(request):
    """
    Interactive AI Career Copilot Studio:
    1. Conversational Career & Tech Q&A Chatbot
    2. Mock Interview Simulator & Numerical Answer Scorer (out of 10)
    3. Resume Bullet & Content STAR-Method Rewriter / Editor
    """
    profile = request.user.candidate_profile
    
    # Recent or relevant jobs for grounding the Copilot in real job context
    saved_ids = SavedJob.objects.filter(user=request.user).values_list('job_id', flat=True)
    applied_ids = JobApplication.objects.filter(candidate=request.user).values_list('job_id', flat=True)
    context_jobs = Job.objects.filter(Q(id__in=saved_ids) | Q(id__in=applied_ids), is_active=True).distinct()[:8]

    # Pre-curated technical interview questions for instant practice
    sample_questions = [
        {"category": "Machine Learning & AI", "q": "Explain the bias-variance tradeoff in machine learning and how regularization techniques address it."},
        {"category": "Python & Backend", "q": "How does Python handle memory management and what is the difference between concurrency via threading vs multiprocessing vs asyncio?"},
        {"category": "Databases & SQL", "q": "How does B-Tree indexing accelerate database lookups, and under what circumstances can adding an index degrade overall write performance?"},
        {"category": "System Design", "q": "How would you design a scalable rate limiter for a public REST API handling 100,000 requests per second?"},
        {"category": "Behavioral / STAR", "q": "Tell me about a complex technical problem or bug you diagnosed in a past project. How did you identify the root cause and resolve it?"}
    ]

    has_uploaded_resume = bool(profile.resume_file or profile.resume_extracted_text)
    resume_file_name = os.path.basename(profile.resume_file.name) if profile.resume_file else ''

    return render(request, 'candidate/copilot.html', {
        'profile': profile,
        'context_jobs': context_jobs,
        'sample_questions': sample_questions,
        'has_uploaded_resume': has_uploaded_resume,
        'resume_file_name': resume_file_name,
        'resume_extracted_text': profile.resume_extracted_text or '',
    })


@login_required
@candidate_required
@require_POST
def candidate_copilot_api(request):
    """
    API endpoint handling asynchronous Copilot interactions:
    - 'chat': Free-form career & interview advice
    - 'evaluate_answer': Technical grading of candidate's interview answer (score out of 10)
    - 'edit_resume': STAR-method resume bullet optimization & rewriting
    """
    try:
        if request.content_type == 'application/json':
            payload = json.loads(request.body.decode('utf-8'))
        else:
            payload = request.POST.dict()
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': f'Invalid request payload: {e}'}, status=400)

    action = payload.get('action', 'chat')
    profile = request.user.candidate_profile
    cand_data = profile.to_engine_dict()
    cand_data['projects'] = profile.projects or ''
    cand_data['bio'] = profile.bio or ''
    cand_data['resume_extracted_text'] = (profile.resume_extracted_text or '')[:3000]

    target_job = None
    job_id = payload.get('job_id')
    if job_id:
        try:
            job_obj = Job.objects.filter(id=int(job_id)).first()
            if job_obj:
                target_job = job_obj.to_engine_dict()
        except (ValueError, TypeError):
            pass

    if action == 'chat':
        message = payload.get('message', '').strip()
        if not message:
            return JsonResponse({'status': 'error', 'message': 'Message text is required.'}, status=400)

        history = payload.get('history', [])
        result = gemini_service.chat_career_copilot(
            message=message,
            candidate_data=cand_data,
            history=history,
            target_job=target_job
        )

        # Cache interaction
        AIInteraction.objects.create(
            user=request.user,
            job_id=job_id if target_job else None,
            interaction_type='copilot_chat',
            input_hash=hashlib.md5(f"{message[:60]}-{request.user.id}".encode('utf-8')).hexdigest(),
            response_payload=result,
            is_fallback=result.get('is_fallback', False)
        )
        return JsonResponse({'status': 'ok', 'data': result})

    elif action == 'evaluate_answer':
        question = payload.get('question', '').strip()
        user_answer = payload.get('answer', '').strip()
        if not question or not user_answer:
            return JsonResponse({'status': 'error', 'message': 'Both question and answer are required for evaluation.'}, status=400)

        target_role = payload.get('target_role') or (target_job.get('title') if target_job else cand_data.get('preferred_role', 'Software Engineer'))
        result = gemini_service.evaluate_interview_answer(
            question=question,
            user_answer=user_answer,
            target_role=target_role,
            target_job=target_job
        )

        AIInteraction.objects.create(
            user=request.user,
            job_id=job_id if target_job else None,
            interaction_type='evaluate_answer',
            input_hash=hashlib.md5(f"{question[:40]}-{user_answer[:40]}".encode('utf-8')).hexdigest(),
            response_payload=result,
            is_fallback=result.get('is_fallback', False)
        )
        return JsonResponse({'status': 'ok', 'data': result})

    elif action == 'edit_resume':
        text_to_edit = payload.get('text', '').strip()
        if not text_to_edit:
            return JsonResponse({'status': 'error', 'message': 'Draft resume text is required.'}, status=400)

        instruction = payload.get('instruction', 'Optimize with STAR method and quantified metrics')
        target_role = payload.get('target_role') or (target_job.get('title') if target_job else cand_data.get('preferred_role', 'Software Engineer'))
        result = gemini_service.edit_and_optimize_resume(
            text_to_edit=text_to_edit,
            target_role=target_role,
            instruction=instruction
        )

        AIInteraction.objects.create(
            user=request.user,
            job_id=job_id if target_job else None,
            interaction_type='resume_edit',
            input_hash=hashlib.md5(f"{text_to_edit[:50]}-{instruction[:30]}".encode('utf-8')).hexdigest(),
            response_payload=result,
            is_fallback=result.get('is_fallback', False)
        )
        return JsonResponse({'status': 'ok', 'data': result})

    elif action == 'apply_to_profile':
        field = payload.get('field', 'projects')  # 'projects', 'bio', 'resume_text'
        content = payload.get('content', '').strip()
        skills = payload.get('skills', '').strip()

        if field == 'bio' and content:
            profile.bio = content
        elif field == 'projects' and content:
            if profile.projects and content not in profile.projects:
                profile.projects = f"{profile.projects}\n\n• {content}".strip()
            else:
                profile.projects = content
        elif field == 'resume_text' and content:
            profile.resume_extracted_text = content
        elif field == 'all':
            if payload.get('bio'):
                profile.bio = payload.get('bio').strip()
            if payload.get('projects'):
                profile.projects = payload.get('projects').strip()

        # Merge any extracted or new skills
        if skills:
            curr_skills = profile.get_skills_list()
            new_s = [s.strip() for s in skills.split(',') if s.strip()]
            profile.skills = ", ".join(list(dict.fromkeys(curr_skills + new_s)))

        profile.save()
        return JsonResponse({
            'status': 'ok',
            'message': 'Successfully synced and saved into your Candidate Profile! Match scores will reflect your updated achievements.'
        })

    return JsonResponse({'status': 'error', 'message': f'Unknown action: {action}'}, status=400)
