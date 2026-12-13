import os
import io
import json
import unittest
from unittest.mock import patch, MagicMock
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile

from jobs_portal.models import CandidateProfile, RecruiterProfile, Job, JobApplication, SavedJob, AIInteraction
from services import recommendation_service, gemini_service, resume_service
# Alias recommendation_service as recommendation_engine for test suite compatibility
from services import recommendation_service as recommendation_engine

User = get_user_model()


class AuthenticationTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_candidate_registration(self):
        response = self.client.post(reverse('candidate_register'), {
            'username': 'new_cand',
            'first_name': 'New',
            'last_name': 'Candidate',
            'email': 'new_cand@example.com',
            'skills': 'Python, Django, PostgreSQL',
            'preferred_role': 'Backend Developer',
            'preferred_location': 'Noida',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!'
        })
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username='new_cand')
        self.assertTrue(user.is_candidate())
        self.assertTrue(hasattr(user, 'candidate_profile'))
        self.assertEqual(user.candidate_profile.preferred_role, 'Backend Developer')

    def test_recruiter_registration(self):
        response = self.client.post(reverse('recruiter_register'), {
            'username': 'new_recruiter',
            'first_name': 'Jane',
            'last_name': 'Doe',
            'email': 'jane@company.com',
            'company_name': 'Acme Corp',
            'designation': 'Talent Lead',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!'
        })
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username='new_recruiter')
        self.assertTrue(user.is_recruiter())
        self.assertTrue(hasattr(user, 'recruiter_profile'))
        self.assertEqual(user.recruiter_profile.company_name, 'Acme Corp')

    def test_login_and_logout(self):
        User.objects.create_user(username='test_user', password='password123', role='candidate')
        login_resp = self.client.post(reverse('login'), {'username': 'test_user', 'password': 'password123'})
        self.assertEqual(login_resp.status_code, 302)
        
        logout_resp = self.client.get(reverse('logout'))
        self.assertEqual(logout_resp.status_code, 302)

    def test_role_restrictions(self):
        cand = User.objects.create_user(username='cand1', password='password123', role='candidate')
        CandidateProfile.objects.create(user=cand, skills='Python')
        
        recruiter = User.objects.create_user(username='rec1', password='password123', role='recruiter')
        RecruiterProfile.objects.create(user=recruiter, company_name='RecCorp')

        # Candidate attempting to access recruiter dashboard
        self.client.login(username='cand1', password='password123')
        resp = self.client.get(reverse('recruiter_dashboard'))
        self.assertEqual(resp.status_code, 302)  # Redirected away

        # Recruiter attempting to access candidate recommendations
        self.client.login(username='rec1', password='password123')
        resp = self.client.get(reverse('candidate_recommendations'))
        self.assertEqual(resp.status_code, 302)  # Redirected away


class JobManagementTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.recruiter1 = User.objects.create_user(username='rec1', password='password123', role='recruiter')
        self.recruiter2 = User.objects.create_user(username='rec2', password='password123', role='recruiter')
        RecruiterProfile.objects.create(user=self.recruiter1, company_name='Corp 1')
        RecruiterProfile.objects.create(user=self.recruiter2, company_name='Corp 2')

    def test_create_job(self):
        self.client.login(username='rec1', password='password123')
        resp = self.client.post(reverse('recruiter_job_create'), {
            'title': 'Senior Python Architect',
            'company': 'Corp 1',
            'category': 'Software Engineering',
            'location': 'Noida',
            'salary_range': '₹15 - ₹20 LPA',
            'experience_required': '5+ years',
            'employment_type': 'Full-Time',
            'required_skills': 'Python, Django, Kubernetes, AWS',
            'description': 'Lead architectural design for high scale distributed systems.',
            'is_active': True
        })
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(Job.objects.filter(title='Senior Python Architect', recruiter=self.recruiter1).exists())

    def test_edit_own_job(self):
        job = Job.objects.create(
            recruiter=self.recruiter1, title='Old Title', company='Corp 1',
            location='Noida', required_skills='Python', description='Desc'
        )
        self.client.login(username='rec1', password='password123')
        resp = self.client.post(reverse('recruiter_job_edit', args=[job.id]), {
            'title': 'Updated Title',
            'company': 'Corp 1',
            'category': 'Software Engineering',
            'location': 'Noida',
            'salary_range': '₹10 LPA',
            'experience_required': '2 years',
            'employment_type': 'Full-Time',
            'required_skills': 'Python, SQL',
            'description': 'Updated Desc',
            'is_active': True
        })
        self.assertEqual(resp.status_code, 302)
        job.refresh_from_db()
        self.assertEqual(job.title, 'Updated Title')

    def test_prevent_unauthorized_job_modification(self):
        job = Job.objects.create(
            recruiter=self.recruiter1, title='Private Job', company='Corp 1',
            location='Noida', required_skills='Python', description='Desc'
        )
        # Login as recruiter 2
        self.client.login(username='rec2', password='password123')
        resp = self.client.post(reverse('recruiter_job_edit', args=[job.id]), {'title': 'Hacked Title'})
        self.assertEqual(resp.status_code, 403)

        del_resp = self.client.post(reverse('recruiter_job_delete', args=[job.id]))
        self.assertEqual(del_resp.status_code, 403)
        self.assertTrue(Job.objects.filter(id=job.id).exists())


class ApplicationTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.candidate = User.objects.create_user(username='cand1', password='password123', role='candidate')
        self.profile = CandidateProfile.objects.create(
            user=self.candidate, skills='Python, SQL', preferred_location='Noida'
        )
        self.recruiter = User.objects.create_user(username='rec1', password='password123', role='recruiter')
        self.job = Job.objects.create(
            recruiter=self.recruiter, title='Backend Intern', company='Tech Corp',
            location='Noida', required_skills='Python, SQL', description='Backend internship.'
        )

    def test_apply_and_duplicate_prevention(self):
        self.client.login(username='cand1', password='password123')
        # First application
        resp = self.client.post(reverse('apply_to_job', args=[self.job.id]), {'cover_letter': 'Hello'})
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(JobApplication.objects.filter(candidate=self.candidate, job=self.job).count(), 1)

        # Duplicate application
        resp2 = self.client.post(reverse('apply_to_job', args=[self.job.id]), {'cover_letter': 'Again'})
        self.assertEqual(JobApplication.objects.filter(candidate=self.candidate, job=self.job).count(), 1)

    def test_withdraw_application(self):
        app = JobApplication.objects.create(job=self.job, candidate=self.candidate, status='applied')
        self.client.login(username='cand1', password='password123')
        resp = self.client.post(reverse('withdraw_application', args=[app.id]))
        self.assertEqual(resp.status_code, 302)
        app.refresh_from_db()
        self.assertEqual(app.status, 'withdrawn')

    def test_recruiter_status_update_permissions(self):
        app = JobApplication.objects.create(job=self.job, candidate=self.candidate, status='applied')
        
        # Owner recruiter updates status
        self.client.login(username='rec1', password='password123')
        resp = self.client.post(reverse('update_application_status', args=[app.id]), {'status': 'shortlisted'})
        self.assertEqual(resp.status_code, 302)
        app.refresh_from_db()
        self.assertEqual(app.status, 'shortlisted')

        # Another recruiter attempts to update status
        rec2 = User.objects.create_user(username='rec2', password='password123', role='recruiter')
        self.client.login(username='rec2', password='password123')
        resp2 = self.client.post(reverse('update_application_status', args=[app.id]), {'status': 'rejected'})
        self.assertEqual(resp2.status_code, 403)
        app.refresh_from_db()
        self.assertEqual(app.status, 'shortlisted')


class RecommendationEngineTests(TestCase):
    def test_slide_7_formula_scoring(self):
        user = {
            "name": "Test Aarav",
            "skills": "Python, Machine Learning, Scikit-Learn, SQL, Git, Pandas",
            "education": "B.Tech CSE",
            "experience_years": 1.0,
            "preferred_role": "Python Developer",
            "preferred_location": "Noida",
            "bio": "Enthusiastic CS student building web and desktop systems."
        }
        job = {
            "title": "Junior Python Developer",
            "company": "TechNova Solutions",
            "category": "Software Engineering",
            "location": "Noida",
            "required_skills": "Python, Django, REST API, Git, SQL, OOP",
            "description": "Junior Python Developer developing REST APIs using Django."
        }
        ranked = recommendation_engine.rank_jobs_for_user(user, [job])
        self.assertEqual(len(ranked), 1)
        res = ranked[0]
        # Match score must be between 0.0 and 100.0%
        self.assertGreaterEqual(res["match_score"], 0.0)
        self.assertLessEqual(res["match_score"], 100.0)
        self.assertIn("python", res["matched_skills"])
        self.assertIn("sql", res["matched_skills"])
        self.assertIn("git", res["matched_skills"])
        self.assertIn("django", res["missing_skills"])

    def test_canonical_synonym_normalization(self):
        self.assertEqual(recommendation_engine.normalize_skill("ml"), "machine learning")
        self.assertEqual(recommendation_engine.normalize_skill("reactjs"), "react.js")
        self.assertEqual(recommendation_engine.normalize_skill("js"), "javascript")
        self.assertEqual(recommendation_engine.normalize_skill("postgres"), "postgresql")
        self.assertEqual(recommendation_engine.normalize_skill("dl"), "deep learning")
        self.assertEqual(recommendation_engine.normalize_skill("nlp"), "natural language processing")
        self.assertEqual(recommendation_engine.normalize_skill("aws"), "amazon web services")
        self.assertEqual(recommendation_engine.normalize_skill("k8s"), "kubernetes")
        self.assertEqual(recommendation_engine.normalize_skill("drf"), "django rest framework")

    def test_abbreviation_expansion_and_tfidf_matching(self):
        user = {
            "skills": "Python, ML, DL, NLP, AWS, K8s, DRF, Postgres",
            "preferred_role": "ML Engineer",
            "preferred_location": "Bengaluru",
            "bio": "Experienced with cloud and AI systems.",
            "education": "B.Tech"
        }
        job = {
            "title": "Machine Learning Engineer",
            "category": "Data Science & AI",
            "location": "Bengaluru",
            "required_skills": "Python, Machine Learning, Deep Learning, Natural Language Processing, Amazon Web Services, Kubernetes, Django REST Framework, PostgreSQL",
            "description": "Develop scalable AI recommendation models with cloud deployment pipelines."
        }
        ranked = recommendation_engine.rank_jobs_for_user(user, [job])
        res = ranked[0]
        # All 8 skills must match despite abbreviation alternations
        self.assertEqual(res["skill_overlap_pct"], 100.0)
        self.assertEqual(len(res["missing_skills"]), 0)
        # Cosine similarity must be robustly above 50%
        self.assertGreaterEqual(res["cosine_similarity_pct"], 50.0)
        self.assertGreaterEqual(res["match_score"], 80.0)

    def test_ncr_metro_clustering(self):
        loc_score = recommendation_engine.compute_location_match("Noida", "Gurugram")
        self.assertEqual(loc_score, 0.85)
        self.assertEqual(recommendation_engine.compute_location_match("Noida", "Noida"), 1.0)
        self.assertEqual(recommendation_engine.compute_location_match("Remote", "Bengaluru"), 1.0)

    def test_empty_candidate_profile_edge_case(self):
        empty_user = {"skills": "", "bio": "", "education": "", "preferred_location": ""}
        empty_job = {"title": "Engineer", "required_skills": "", "description": ""}
        ranked = recommendation_engine.rank_jobs_for_user(empty_user, [empty_job])
        self.assertEqual(len(ranked), 1)
        self.assertGreaterEqual(ranked[0]["match_score"], 0.0)


class AIServiceTests(TestCase):
    def test_missing_api_key_fallback(self):
        with patch.object(gemini_service, '_get_api_key', return_value=''):
            res = gemini_service.explain_job_match(
                {"name": "Tester", "skills": "Python"},
                {"title": "Dev", "company": "Co", "required_skills": "Python, Django"},
                {"match_score": 50.0, "matched_skills": ["python"], "missing_skills": ["django"]}
            )
            self.assertTrue(res.get("is_fallback"))
            self.assertIn("relevance_summary", res)
            self.assertIn("strengths_alignment", res)

    @patch('services.gemini_service._get_genai_client')
    def test_successful_mocked_gemini_response(self, mock_get_client):
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.text = '{"relevance_summary": "Great match.", "strengths_alignment": ["Python"], "missing_requirements": ["Django"], "actionable_improvements": ["Build Django project"], "verdict": "High Fit"}'
        mock_client.models.generate_content.return_value = mock_response
        mock_get_client.return_value = mock_client

        res = gemini_service.explain_job_match(
            {"name": "Tester", "skills": "Python"},
            {"title": "Dev", "company": "Co", "required_skills": "Python"},
            {"match_score": 85.0, "matched_skills": ["python"], "missing_skills": []}
        )
        self.assertFalse(res.get("is_fallback"))
        self.assertEqual(res["verdict"], "High Fit")
        self.assertEqual(res["relevance_summary"], "Great match.")

    @patch('services.gemini_service._get_genai_client')
    def test_api_quota_or_timeout_fallback(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = Exception("ResourceExhausted: Quota exceeded (429)")
        mock_get_client.return_value = mock_client

        res = gemini_service.generate_interview_prep(
            {"name": "Tester", "skills": "Python"},
            {"title": "Python Dev", "required_skills": "Python, Django"}
        )
        self.assertTrue(res.get("is_fallback"))
        self.assertIn("questions", res)
        self.assertGreater(len(res["questions"]), 0)


class ResumeProcessingTests(TestCase):
    def test_valid_pdf_generation_and_extraction(self):
        import reportlab.pdfgen.canvas as canvas
        buf = io.BytesIO()
        c = canvas.Canvas(buf)
        c.drawString(100, 750, "Aarav Sharma - Software Engineer")
        c.drawString(100, 730, "Skills: Python, Django, SQL, Machine Learning, Git")
        c.drawString(100, 710, "Education: B.Tech in Computer Science")
        c.save()
        buf.seek(0)

        res = resume_service.extract_text_from_pdf(buf)
        self.assertTrue(res["success"])
        self.assertIn("Python", res["text"])

        # Test skill heuristics
        skills = resume_service.extract_skills_heuristic(res["text"])
        self.assertIn("Python", skills)
        self.assertIn("Django", skills)
        self.assertIn("Sql", [s.title() for s in skills])

    def test_invalid_file_extension(self):
        fake_file = SimpleUploadedFile("resume.txt", b"plain text", content_type="text/plain")
        val = resume_service.validate_pdf_resume(fake_file)
        self.assertFalse(val["valid"])
        self.assertIn("Only PDF files", val["error"])

    def test_oversized_file(self):
        fake_file = SimpleUploadedFile("large_resume.pdf", b"x" * (6 * 1024 * 1024), content_type="application/pdf")
        val = resume_service.validate_pdf_resume(fake_file)
        self.assertFalse(val["valid"])
        self.assertIn("exceeds the 5MB limit", val["error"])

    def test_empty_or_corrupt_file(self):
        corrupt_file = io.BytesIO(b"not a valid pdf content")
        res = resume_service.extract_text_from_pdf(corrupt_file)
        self.assertFalse(res["success"])


class RestAPITests(TestCase):
    def setUp(self):
        self.client = Client()
        self.candidate = User.objects.create_user(
            username='api_cand', password='password123', role='candidate',
            first_name='API', last_name='Candidate'
        )
        self.profile = CandidateProfile.objects.create(
            user=self.candidate, skills='Python, SQL, Machine Learning',
            preferred_role='ML Engineer', preferred_location='Bengaluru'
        )
        self.recruiter = User.objects.create_user(
            username='api_rec', password='password123', role='recruiter'
        )
        self.rec_profile = RecruiterProfile.objects.create(
            user=self.recruiter, company_name='API Tech Labs'
        )
        self.job = Job.objects.create(
            recruiter=self.recruiter, title='ML Engineer', company='API Tech Labs',
            location='Bengaluru', required_skills='Python, SQL, Machine Learning',
            description='Build ML models and recommendation algorithms.'
        )

    def test_api_jobs_list(self):
        resp = self.client.get(reverse('api_job_list_create'))
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertGreaterEqual(len(data), 1)

    def test_api_candidate_recommendations(self):
        self.client.login(username='api_cand', password='password123')
        resp = self.client.get(reverse('api_recommendations'))
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertGreaterEqual(len(data), 1)
        self.assertIn('match_score', data[0])
        self.assertIn('matched_skills', data[0])

    def test_api_apply_to_job(self):
        self.client.login(username='api_cand', password='password123')
        resp = self.client.post(
            reverse('api_apply_job', args=[self.job.id]),
            {'cover_letter': 'Very interested in ML.'},
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.assertEqual(data['status'], 'applied')

    def test_api_recruiter_view_applicants(self):
        # Create application
        JobApplication.objects.create(job=self.job, candidate=self.candidate, status='applied')
        self.client.login(username='api_rec', password='password123')
        resp = self.client.get(reverse('api_job_applicants', args=[self.job.id]))
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['candidate']['username'], 'api_cand')

    def test_api_ai_explain_match(self):
        self.client.login(username='api_cand', password='password123')
        resp = self.client.post(
            reverse('api_explain_match'),
            {'job_id': self.job.id},
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn('score_data', data)
        self.assertIn('explanation', data)


class CareerCopilotTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.candidate = User.objects.create_user(
            username='copilot_cand', password='password123', role='candidate',
            first_name='Alex', email='alex@example.com'
        )
        self.profile = CandidateProfile.objects.create(
            user=self.candidate, skills='Python, PyTorch, Scikit-Learn, SQL',
            preferred_role='Machine Learning Engineer', preferred_location='Bengaluru'
        )

    def test_copilot_view_requires_login(self):
        resp = self.client.get(reverse('candidate_copilot'))
        self.assertEqual(resp.status_code, 302)

    def test_copilot_view_accessible_for_candidate(self):
        self.client.login(username='copilot_cand', password='password123')
        resp = self.client.get(reverse('candidate_copilot'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'AI Career Copilot & Mock Interview Studio')

    def test_copilot_view_with_uploaded_resume(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        self.profile.resume_file = SimpleUploadedFile("my_test_resume.pdf", b"%PDF-1.4 dummy content")
        self.profile.resume_extracted_text = "Extracted machine learning resume content"
        self.profile.save()

        self.client.login(username='copilot_cand', password='password123')
        resp = self.client.get(reverse('candidate_copilot'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'my_test_resume')
        self.assertContains(resp, 'Extracted machine learning resume content')

    def test_copilot_chat_api(self):
        self.client.login(username='copilot_cand', password='password123')
        resp = self.client.post(
            reverse('candidate_copilot_api'),
            json.dumps({'action': 'chat', 'message': 'How can I prepare for an ML interview?'}),
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['status'], 'ok')
        self.assertIn('reply', data['data'])

    def test_copilot_chat_refine_resume_returns_bullet_points(self):
        self.client.login(username='copilot_cand', password='password123')
        resp = self.client.post(
            reverse('candidate_copilot_api'),
            json.dumps({'action': 'chat', 'message': 'Refine my project into resume bullet points'}),
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['status'], 'ok')
        self.assertIn('reply', data['data'])
        self.assertIn('bullet_points', data['data'])
        self.assertGreaterEqual(len(data['data']['bullet_points']), 1)

    def test_copilot_evaluate_answer_api(self):
        self.client.login(username='copilot_cand', password='password123')
        resp = self.client.post(
            reverse('candidate_copilot_api'),
            json.dumps({
                'action': 'evaluate_answer',
                'question': 'Explain the bias-variance tradeoff.',
                'answer': 'Bias occurs from overly simplistic models that underfit. Variance occurs from overly complex models that overfit training noise. Regularization like L1 and L2 helps control variance.'
            }),
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['status'], 'ok')
        res = data['data']
        self.assertIn('score', res)
        self.assertGreaterEqual(float(res['score']), 1.0)
        self.assertLessEqual(float(res['score']), 10.0)
        self.assertIn('model_answer', res)
        self.assertIn('strengths', res)

    def test_copilot_edit_resume_api(self):
        self.client.login(username='copilot_cand', password='password123')
        resp = self.client.post(
            reverse('candidate_copilot_api'),
            json.dumps({
                'action': 'edit_resume',
                'text': 'Developed a python web recommendation model.',
                'instruction': 'Optimize with STAR method and quantified metrics'
            }),
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['status'], 'ok')
        res = data['data']
        self.assertIn('star_optimized_version', res)
        self.assertIn('action_verbs_used', res)

    def test_copilot_apply_to_profile_api(self):
        self.client.login(username='copilot_cand', password='password123')
        star_achievement = "Architected a distributed microservices pipeline using Python & Docker, decreasing inference latency by 42%."
        resp = self.client.post(
            reverse('candidate_copilot_api'),
            json.dumps({
                'action': 'apply_to_profile',
                'field': 'projects',
                'content': star_achievement,
                'skills': 'Docker, Kubernetes, Redis'
            }),
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['status'], 'ok')
        self.assertIn('Successfully synced', data['message'])

        # Verify CandidateProfile was updated in the database
        self.profile.refresh_from_db()
        self.assertIn('Architected a distributed microservices pipeline', self.profile.projects)
        self.assertIn('Docker', self.profile.skills)
        self.assertIn('Kubernetes', self.profile.skills)

    def test_copilot_apply_resume_text_to_profile(self):
        self.client.login(username='copilot_cand', password='password123')
        new_resume = "Updated comprehensive resume: Python Engineer with 3 years of ML pipeline experience."
        resp = self.client.post(
            reverse('candidate_copilot_api'),
            json.dumps({
                'action': 'apply_to_profile',
                'field': 'resume_text',
                'content': new_resume
            }),
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 200)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.resume_extracted_text, new_resume)



