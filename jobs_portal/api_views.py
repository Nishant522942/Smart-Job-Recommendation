import hashlib
from rest_framework import status, views, permissions
from rest_framework.response import Response
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.shortcuts import get_object_or_404

from .models import Job, JobApplication, CandidateProfile, RecruiterProfile, AIInteraction, SavedJob
from .serializers import (
    UserSerializer, JobSerializer, JobApplicationSerializer,
    CandidateProfileSerializer, AIInteractionSerializer
)
from services.recommendation_service import (
    rank_jobs_for_candidate, evaluate_job_match, rank_applicants_for_job
)
from services import gemini_service, resume_service

User = get_user_model()


# =====================================================================
# API AUTHENTICATION ENDPOINTS
# =====================================================================

class APIRegisterView(views.APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        email = request.data.get('email', '')
        role = request.data.get('role', 'candidate')
        first_name = request.data.get('first_name', '')
        last_name = request.data.get('last_name', '')

        if not username or not password:
            return Response({'error': 'Username and password are required.'}, status=status.HTTP_400_BAD_REQUEST)

        if User.objects.filter(username=username).exists():
            return Response({'error': 'Username is already taken.'}, status=status.HTTP_400_BAD_REQUEST)

        user = User.objects.create_user(
            username=username,
            password=password,
            email=email,
            first_name=first_name,
            last_name=last_name,
            role=role if role in ['candidate', 'recruiter'] else 'candidate'
        )

        if user.role == 'candidate':
            skills = request.data.get('skills', '')
            preferred_role = request.data.get('preferred_role', '')
            preferred_location = request.data.get('preferred_location', '')
            CandidateProfile.objects.create(
                user=user,
                skills=skills,
                preferred_role=preferred_role,
                preferred_location=preferred_location
            )
        else:
            company_name = request.data.get('company_name', 'Tech Enterprise')
            RecruiterProfile.objects.create(user=user, company_name=company_name)

        login(request, user)
        return Response({
            'message': 'User registered successfully',
            'user': UserSerializer(user).data
        }, status=status.HTTP_201_CREATED)


class APILoginView(views.APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return Response({
                'message': 'Login successful',
                'user': UserSerializer(user).data
            })
        return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)


class APILogoutView(views.APIView):
    def post(self, request):
        logout(request)
        return Response({'message': 'Logged out successfully'})


# =====================================================================
# API JOBS ENDPOINTS
# =====================================================================

class APIJobListCreateView(views.APIView):
    def get_permissions(self):
        if self.request.method == 'POST':
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]

    def get(self, request):
        jobs = Job.objects.filter(is_active=True)
        q = request.query_params.get('q')
        category = request.query_params.get('category')
        location = request.query_params.get('location')

        if q:
            jobs = jobs.filter(title__icontains=q)
        if category:
            jobs = jobs.filter(category__iexact=category)
        if location:
            jobs = jobs.filter(location__icontains=location)

        serializer = JobSerializer(jobs, many=True)
        return Response(serializer.data)

    def post(self, request):
        if not (request.user.is_recruiter() or request.user.is_staff):
            return Response({'error': 'Only recruiters can post jobs.'}, status=status.HTTP_403_FORBIDDEN)

        serializer = JobSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(recruiter=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class APIJobDetailUpdateDeleteView(views.APIView):
    def get_permissions(self):
        if self.request.method in ['PATCH', 'PUT', 'DELETE']:
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]

    def get(self, request, pk):
        job = get_object_or_404(Job, pk=pk)
        return Response(JobSerializer(job).data)

    def patch(self, request, pk):
        job = get_object_or_404(Job, pk=pk)
        if job.recruiter != request.user and not request.user.is_staff:
            return Response({'error': 'You do not own this job listing.'}, status=status.HTTP_403_FORBIDDEN)
        serializer = JobSerializer(job, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        job = get_object_or_404(Job, pk=pk)
        if job.recruiter != request.user and not request.user.is_staff:
            return Response({'error': 'You do not own this job listing.'}, status=status.HTTP_403_FORBIDDEN)
        job.delete()
        return Response({'message': 'Job deleted successfully.'}, status=status.HTTP_204_NO_CONTENT)


# =====================================================================
# API RECOMMENDATION ENDPOINTS
# =====================================================================

class APIRecommendationsView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not (request.user.is_candidate() or request.user.is_staff):
            return Response({'error': 'Recommendations are reserved for candidates.'}, status=status.HTTP_403_FORBIDDEN)

        profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
        active_jobs = list(Job.objects.filter(is_active=True))

        # Check for weight query params
        try:
            w_skills = float(request.query_params.get('w_skills', 0.50))
            w_cosine = float(request.query_params.get('w_cosine', 0.35))
            w_loc = float(request.query_params.get('w_loc', 0.15))
            total_w = w_skills + w_cosine + w_loc
            weights = {
                "skills": w_skills / total_w,
                "cosine": w_cosine / total_w,
                "location": w_loc / total_w
            } if total_w > 0 else None
        except (ValueError, TypeError):
            weights = None

        ranked = rank_jobs_for_candidate(profile, active_jobs, weights)
        return Response(ranked)


class APIJobMatchView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        job = get_object_or_404(Job, pk=pk)
        profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
        match_data = evaluate_job_match(profile, job)
        return Response(match_data)


# =====================================================================
# API APPLICATION ENDPOINTS
# =====================================================================

class APIApplyJobView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        if not request.user.is_candidate():
            return Response({'error': 'Only candidates can apply.'}, status=status.HTTP_403_FORBIDDEN)

        job = get_object_or_404(Job, pk=pk, is_active=True)
        profile, _ = CandidateProfile.objects.get_or_create(user=request.user)

        if JobApplication.objects.filter(job=job, candidate=request.user).exists():
            return Response({'error': 'Application already exists for this job.'}, status=status.HTTP_400_BAD_REQUEST)

        score_info = evaluate_job_match(profile, job)
        cover_letter = request.data.get('cover_letter', '')

        app = JobApplication.objects.create(
            job=job,
            candidate=request.user,
            cover_letter=cover_letter,
            match_score_snapshot=score_info.get('match_score', 0.0),
            status='applied'
        )
        return Response(JobApplicationSerializer(app).data, status=status.HTTP_201_CREATED)


class APICandidateApplicationsView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not request.user.is_candidate():
            return Response({'error': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)
        apps = JobApplication.objects.filter(candidate=request.user)
        return Response(JobApplicationSerializer(apps, many=True).data)


class APIRecruiterJobApplicantsView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        job = get_object_or_404(Job, pk=pk)
        if job.recruiter != request.user and not request.user.is_staff:
            return Response({'error': 'You do not own this job listing.'}, status=status.HTTP_403_FORBIDDEN)

        apps = JobApplication.objects.filter(job=job).select_related('candidate')
        results = []
        for a in apps:
            profile = getattr(a.candidate, 'candidate_profile', None)
            score_data = evaluate_job_match(profile, job) if profile else {}
            results.append({
                'application_id': a.id,
                'candidate': UserSerializer(a.candidate).data,
                'status': a.status,
                'match_score': score_data.get('match_score', a.match_score_snapshot),
                'matched_skills': score_data.get('matched_skills', []),
                'missing_skills': score_data.get('missing_skills', []),
                'applied_at': a.applied_at
            })
        results.sort(key=lambda x: x['match_score'], reverse=True)
        return Response(results)


class APIApplicationStatusUpdateView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, pk):
        application = get_object_or_404(JobApplication, pk=pk)
        if application.job.recruiter != request.user and not request.user.is_staff:
            return Response({'error': 'You do not own the job for this application.'}, status=status.HTTP_403_FORBIDDEN)

        new_status = request.data.get('status')
        valid_statuses = [k for k, v in JobApplication.STATUS_CHOICES]
        if new_status not in valid_statuses:
            return Response({'error': f'Invalid status. Choices: {valid_statuses}'}, status=status.HTTP_400_BAD_REQUEST)

        application.status = new_status
        application.save()
        return Response(JobApplicationSerializer(application).data)


# =====================================================================
# API AI ENDPOINTS
# =====================================================================

class APIExplainMatchView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        job_id = request.data.get('job_id')
        job = get_object_or_404(Job, id=job_id)
        profile, _ = CandidateProfile.objects.get_or_create(user=request.user)

        score_data = evaluate_job_match(profile, job)
        cand_dict = profile.to_engine_dict()
        job_dict = job.to_engine_dict()

        explanation = gemini_service.explain_job_match(cand_dict, job_dict, score_data)
        return Response({'score_data': score_data, 'explanation': explanation})


class APISummarizeResumeView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
        text = request.data.get('text') or profile.resume_extracted_text
        if not text:
            return Response({'error': 'No resume text provided.'}, status=status.HTTP_400_BAD_REQUEST)

        summary = gemini_service.summarize_resume(text, request.user.get_full_name())
        return Response(summary)


class APIInterviewPrepView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        job_id = request.data.get('job_id')
        job = get_object_or_404(Job, id=job_id)
        profile, _ = CandidateProfile.objects.get_or_create(user=request.user)

        cand_dict = profile.to_engine_dict()
        job_dict = job.to_engine_dict()

        prep_data = gemini_service.generate_interview_prep(cand_dict, job_dict)
        return Response(prep_data)


class APILearningPathView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        job_id = request.data.get('job_id')
        job = get_object_or_404(Job, id=job_id)
        profile, _ = CandidateProfile.objects.get_or_create(user=request.user)

        score_data = evaluate_job_match(profile, job)
        cand_dict = profile.to_engine_dict()
        job_dict = job.to_engine_dict()

        path_data = gemini_service.generate_learning_path(cand_dict, job_dict, score_data.get('missing_skills', []))
        return Response(path_data)
