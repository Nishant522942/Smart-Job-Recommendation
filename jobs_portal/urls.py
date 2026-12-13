from django.urls import path
from . import views, api_views

urlpatterns = [
    # Public & Auth
    path('', views.home, name='home'),
    path('jobs/', views.job_list, name='job_list'),
    path('jobs/<int:job_id>/', views.job_detail, name='job_detail'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/candidate/', views.candidate_register, name='candidate_register'),
    path('register/recruiter/', views.recruiter_register, name='recruiter_register'),
    path('dashboard/', views.dashboard_redirect, name='dashboard_redirect'),

    # Candidate Portal
    path('candidate/dashboard/', views.candidate_dashboard, name='candidate_dashboard'),
    path('candidate/profile/', views.candidate_profile_view, name='candidate_profile'),
    path('candidate/recommendations/', views.candidate_recommendations_view, name='candidate_recommendations'),
    path('candidate/applications/', views.candidate_applications_view, name='candidate_applications'),
    path('candidate/jobs/<int:job_id>/apply/', views.apply_to_job, name='apply_to_job'),
    path('candidate/applications/<int:application_id>/withdraw/', views.withdraw_application, name='withdraw_application'),
    path('candidate/jobs/<int:job_id>/toggle-save/', views.toggle_save_job, name='toggle_save_job'),
    path('candidate/saved-jobs/', views.candidate_saved_jobs_view, name='candidate_saved_jobs'),
    path('candidate/resume/', views.candidate_resume_view, name='candidate_resume'),
    path('candidate/jobs/<int:job_id>/explain/', views.explain_job_recommendation, name='explain_job_recommendation'),
    path('candidate/interview-prep/', views.candidate_interview_prep_view, name='candidate_interview_prep'),
    path('candidate/learning-path/', views.candidate_learning_path_view, name='candidate_learning_path'),
    path('candidate/copilot/', views.candidate_copilot_view, name='candidate_copilot'),
    path('candidate/copilot/api/', views.candidate_copilot_api, name='candidate_copilot_api'),

    # Recruiter Portal
    path('recruiter/dashboard/', views.recruiter_dashboard, name='recruiter_dashboard'),
    path('recruiter/jobs/', views.recruiter_jobs_list, name='recruiter_jobs'),
    path('recruiter/jobs/create/', views.recruiter_job_create, name='recruiter_job_create'),
    path('recruiter/jobs/<int:job_id>/edit/', views.recruiter_job_edit, name='recruiter_job_edit'),
    path('recruiter/jobs/<int:job_id>/toggle/', views.recruiter_job_toggle, name='recruiter_job_toggle'),
    path('recruiter/jobs/<int:job_id>/delete/', views.recruiter_job_delete, name='recruiter_job_delete'),
    path('recruiter/applicants/', views.recruiter_applicants_view, name='recruiter_applicants'),
    path('recruiter/applications/<int:application_id>/status/', views.update_application_status, name='update_application_status'),

    # REST API - Auth
    path('api/auth/register/', api_views.APIRegisterView.as_view(), name='api_register'),
    path('api/auth/login/', api_views.APILoginView.as_view(), name='api_login'),
    path('api/auth/logout/', api_views.APILogoutView.as_view(), name='api_logout'),

    # REST API - Jobs
    path('api/jobs/', api_views.APIJobListCreateView.as_view(), name='api_job_list_create'),
    path('api/jobs/<int:pk>/', api_views.APIJobDetailUpdateDeleteView.as_view(), name='api_job_detail'),

    # REST API - Recommendations
    path('api/recommendations/', api_views.APIRecommendationsView.as_view(), name='api_recommendations'),
    path('api/jobs/<int:pk>/match/', api_views.APIJobMatchView.as_view(), name='api_job_match'),

    # REST API - Applications
    path('api/jobs/<int:pk>/apply/', api_views.APIApplyJobView.as_view(), name='api_apply_job'),
    path('api/applications/', api_views.APICandidateApplicationsView.as_view(), name='api_candidate_applications'),
    path('api/jobs/<int:pk>/applicants/', api_views.APIRecruiterJobApplicantsView.as_view(), name='api_job_applicants'),
    path('api/applications/<int:pk>/status/', api_views.APIApplicationStatusUpdateView.as_view(), name='api_application_status_update'),

    # REST API - AI Services
    path('api/ai/explain-match/', api_views.APIExplainMatchView.as_view(), name='api_explain_match'),
    path('api/ai/summarize-resume/', api_views.APISummarizeResumeView.as_view(), name='api_summarize_resume'),
    path('api/ai/interview-prep/', api_views.APIInterviewPrepView.as_view(), name='api_interview_prep'),
    path('api/ai/learning-path/', api_views.APILearningPathView.as_view(), name='api_learning_path'),
]
