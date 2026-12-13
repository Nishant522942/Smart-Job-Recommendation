from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from jobs_portal.models import CandidateProfile, RecruiterProfile, Job, JobApplication, SavedJob
import datetime

User = get_user_model()

SEED_JOBS = [
    {
        "title": "Junior Python Developer",
        "company": "TechNova Solutions",
        "category": "Software Engineering",
        "location": "Noida",
        "salary_range": "₹4.5 - ₹6.5 LPA",
        "experience_required": "0-2 years",
        "employment_type": "Full-Time",
        "required_skills": "Python, Django, REST API, Git, SQL, OOP",
        "preferred_skills": "Docker, PostgreSQL, Linux",
        "description": "Looking for a proactive Junior Python Developer to develop backend RESTful APIs using Django and FastAPI. Experience with relational databases (PostgreSQL/MySQL), basic unit testing, and Git version control is desired. Freshers with good projects welcome."
    },
    {
        "title": "Machine Learning Engineer",
        "company": "DataMind Analytics",
        "category": "AI / ML",
        "location": "Bengaluru",
        "salary_range": "₹9.0 - ₹14.0 LPA",
        "experience_required": "1-3 years",
        "employment_type": "Full-Time",
        "required_skills": "Python, Machine Learning, Scikit-Learn, PyTorch, Pandas, TF-IDF, NLP",
        "preferred_skills": "HuggingFace, MLOps, Docker, FastAPI",
        "description": "Design and build production-grade recommendation systems and NLP pipelines. Requires strong proficiency in Python, Scikit-Learn, PyTorch, Pandas, feature engineering, and model deployment."
    },
    {
        "title": "Frontend React Developer",
        "company": "PixelCraft Studios",
        "category": "Frontend Development",
        "location": "Remote",
        "salary_range": "₹6.0 - ₹9.0 LPA",
        "experience_required": "1-3 years",
        "employment_type": "Full-Time",
        "required_skills": "React.js, JavaScript, HTML, CSS, Redux, TailwindCSS, TypeScript",
        "preferred_skills": "Next.js, Jest, Webpack, Figma",
        "description": "Build high-performance, responsive single-page web applications using React.js, TailwindCSS, and state management libraries. Collaborate closely with designers and backend API engineers."
    },
    {
        "title": "Data Analyst",
        "company": "InsightEdge Metrics",
        "category": "Data Science & Analytics",
        "location": "Noida",
        "salary_range": "₹5.0 - ₹7.5 LPA",
        "experience_required": "0-2 years",
        "employment_type": "Full-Time",
        "required_skills": "SQL, Python, Excel, PowerBI, Tableau, Data Visualization, Statistics",
        "preferred_skills": "Pandas, Seaborn, ETL pipelines",
        "description": "Transform raw datasets into actionable executive insights. Must have expertise in complex SQL queries, Python data analysis with Pandas, and interactive dashboard creation in PowerBI or Tableau."
    },
    {
        "title": "Full Stack Web Developer",
        "company": "NexGen Cloud Labs",
        "category": "Software Engineering",
        "location": "Delhi NCR",
        "salary_range": "₹7.0 - ₹11.0 LPA",
        "experience_required": "1-3 years",
        "employment_type": "Full-Time",
        "required_skills": "Python, Node.js, React.js, MongoDB, PostgreSQL, Docker, REST API",
        "preferred_skills": "AWS, CI/CD, Redis, GraphQL",
        "description": "Work across our entire web stack building user-facing features in React and robust APIs using Python/Node.js. Manage database schemas, caching, and CI/CD deployment pipelines."
    },
    {
        "title": "AI / NLP Research Intern",
        "company": "Cognitive Horizons AI",
        "category": "AI / ML",
        "location": "Greater Noida",
        "salary_range": "₹20,000 - ₹35,000 / month",
        "experience_required": "Fresher / Student",
        "employment_type": "Internship",
        "required_skills": "Python, NLP, LLM, Scikit-Learn, Deep Learning, PyTorch, HuggingFace",
        "preferred_skills": "Transformers, Vector Databases, Prompt Engineering",
        "description": "Internship opportunity for 2nd/3rd year engineering students. Experiment with modern NLP models, TF-IDF vectorizers, embeddings, and prompt engineering for content recommendation engines."
    },
    {
        "title": "Backend Java Developer",
        "company": "Fintech Global Corp",
        "category": "Software Engineering",
        "location": "Gurugram",
        "salary_range": "₹8.0 - ₹13.0 LPA",
        "experience_required": "2-4 years",
        "employment_type": "Full-Time",
        "required_skills": "Java, Spring Boot, Microservices, Hibernate, MySQL, Kafka, Redis",
        "preferred_skills": "Docker, Kubernetes, AWS, JUnit",
        "description": "Architect and maintain mission-critical payment processing microservices using Spring Boot, Kafka, and Redis caching. Strong knowledge of multi-threading and distributed systems needed."
    },
    {
        "title": "DevOps & Cloud Engineer",
        "company": "CloudMatrix Systems",
        "category": "Cloud & DevOps",
        "location": "Hyderabad",
        "salary_range": "₹8.5 - ₹13.5 LPA",
        "experience_required": "2-4 years",
        "employment_type": "Full-Time",
        "required_skills": "AWS, Docker, Kubernetes, Linux, CI/CD, Terraform, Python",
        "preferred_skills": "Ansible, Prometheus, Grafana, Bash",
        "description": "Automate infrastructure provisioning and continuous delivery pipelines across AWS environments. Experience with Kubernetes container orchestration and infrastructure as code is key."
    },
    {
        "title": "UI / UX Designer",
        "company": "DesignSphere Studio",
        "category": "Design & Product",
        "location": "Bengaluru",
        "salary_range": "₹5.5 - ₹8.5 LPA",
        "experience_required": "1-3 years",
        "employment_type": "Full-Time",
        "required_skills": "Figma, Wireframing, Prototyping, UI Design, User Research, Adobe XD",
        "preferred_skills": "HTML/CSS basics, Design Systems, Typography",
        "description": "Create intuitive wireframes, mockups, and interactive prototypes for SaaS web platforms and mobile apps. Conduct user interviews and usability tests to iterate on product UX."
    },
    {
        "title": "Cybersecurity Analyst",
        "company": "SecureNet Defense",
        "category": "Cybersecurity",
        "location": "Delhi NCR",
        "salary_range": "₹6.5 - ₹10.0 LPA",
        "experience_required": "1-3 years",
        "employment_type": "Full-Time",
        "required_skills": "Network Security, SIEM, Ethical Hacking, Linux, Wireshark, Python, Cryptography",
        "preferred_skills": "SOC operations, Splunk, Penetration Testing",
        "description": "Monitor security alerts, conduct vulnerability assessments, and investigate incident reports. Develop automated security log auditing scripts using Python and Bash."
    },
    {
        "title": "Mobile App Developer (Flutter/Android)",
        "company": "AppVentures Inc",
        "category": "Mobile Development",
        "location": "Remote",
        "salary_range": "₹6.0 - ₹9.5 LPA",
        "experience_required": "1-3 years",
        "employment_type": "Full-Time",
        "required_skills": "Flutter, Dart, Android, REST API, Firebase, Git",
        "preferred_skills": "iOS Swift, State Management (Bloc/Provider), SQLite",
        "description": "Develop and maintain cross-platform Android and iOS applications using Flutter and Dart. Integrate backend APIs, push notifications, and local offline storage."
    },
    {
        "title": "Quality Assurance Automation Engineer",
        "company": "Apex Quality Labs",
        "category": "QA & Testing",
        "location": "Pune",
        "salary_range": "₹5.0 - ₹8.0 LPA",
        "experience_required": "1-3 years",
        "employment_type": "Full-Time",
        "required_skills": "Selenium, Python, PyTest, Test Automation, JIRA, SQL, API Testing",
        "preferred_skills": "Postman, CI/CD integration, Performance testing",
        "description": "Build automated test suites for web platforms and APIs using Python Selenium and PyTest. Integrate automated test runs with CI/CD build cycles."
    },
    {
        "title": "Data Scientist (Recommendation Systems)",
        "company": "SmartCommerce AI",
        "category": "Data Science & Analytics",
        "location": "Bengaluru",
        "salary_range": "₹11.0 - ₹18.0 LPA",
        "experience_required": "2-5 years",
        "employment_type": "Full-Time",
        "required_skills": "Python, Machine Learning, Collaborative Filtering, Cosine Similarity, Scikit-Learn, SQL, Big Data",
        "preferred_skills": "PySpark, Deep Learning, Cloud Deployment",
        "description": "Work directly on candidate-job matching and e-commerce recommender algorithms using collaborative filtering, content-based TF-IDF cosine similarity, and ranking algorithms."
    },
    {
        "title": "Junior Web Developer",
        "company": "CodeSprint Digital",
        "category": "Software Engineering",
        "location": "Greater Noida",
        "salary_range": "₹3.6 - ₹5.0 LPA",
        "experience_required": "0-1 years",
        "employment_type": "Full-Time",
        "required_skills": "HTML, CSS, JavaScript, PHP, MySQL, WordPress, Git",
        "preferred_skills": "Bootstrap, jQuery, Responsive Web Design",
        "description": "Entry-level role for junior developers to design, develop, and maintain responsive websites for small-to-medium clients. Good understanding of frontend web fundamentals required."
    },
    {
        "title": "Database Administrator (SQL / MongoDB)",
        "company": "CoreDB Enterprise",
        "category": "Database Administration",
        "location": "Noida",
        "salary_range": "₹7.0 - ₹10.5 LPA",
        "experience_required": "2-4 years",
        "employment_type": "Full-Time",
        "required_skills": "MySQL, PostgreSQL, MongoDB, Database Optimization, Backup & Recovery, Linux, SQL",
        "preferred_skills": "Sharding, Replication, Shell Scripting",
        "description": "Manage, tune, and secure database clusters. Implement replication, automated backups, query optimization, and capacity planning for high-traffic applications."
    }
]


class Command(BaseCommand):
    help = 'Seeds database with realistic demonstration jobs, recruiter, candidates, and sample applications'

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.NOTICE("Seeding demonstration data..."))

        # 1. Create Admin
        admin_user, created = User.objects.get_or_create(
            username="admin",
            defaults={
                "email": "admin@example.com",
                "first_name": "System",
                "last_name": "Administrator",
                "role": "admin",
                "is_staff": True,
                "is_superuser": True
            }
        )
        if created:
            admin_user.set_password("admin123")
            admin_user.save()
            self.stdout.write(self.style.SUCCESS("Created admin user: 'admin' / 'admin123'"))

        # 2. Create Recruiter
        recruiter_user, created = User.objects.get_or_create(
            username="recruiter_demo",
            defaults={
                "email": "recruiter@technova.example.com",
                "first_name": "Sarah",
                "last_name": "Jenkins",
                "role": "recruiter"
            }
        )
        if created:
            recruiter_user.set_password("password123")
            recruiter_user.save()
            self.stdout.write(self.style.SUCCESS("Created recruiter user: 'recruiter_demo' / 'password123'"))

        RecruiterProfile.objects.get_or_create(
            user=recruiter_user,
            defaults={
                "company_name": "TechNova Talent Network",
                "company_website": "https://technova.example.com",
                "designation": "Lead Technical Recruiter",
                "company_description": "Premier tech talent collective representing top software engineering and AI innovators across India."
            }
        )

        # 3. Create Primary Candidate: Aarav Sharma
        aarav_user, created = User.objects.get_or_create(
            username="aarav_candidate",
            defaults={
                "email": "aarav.sharma@example.com",
                "first_name": "Aarav",
                "last_name": "Sharma",
                "role": "candidate"
            }
        )
        if created:
            aarav_user.set_password("password123")
            aarav_user.save()
            self.stdout.write(self.style.SUCCESS("Created candidate user: 'aarav_candidate' / 'password123'"))

        CandidateProfile.objects.get_or_create(
            user=aarav_user,
            defaults={
                "skills": "Python, Machine Learning, Scikit-Learn, SQL, Git, Pandas",
                "education": "B.Tech in Computer Science (II Year, AKTU)",
                "experience_years": 1.0,
                "preferred_role": "Python Developer",
                "preferred_location": "Noida",
                "expected_salary": "₹6.0 - ₹9.0 LPA",
                "bio": "Enthusiastic CS student passionate about building AI-driven web applications, recommendation engines, and backend APIs.",
                "projects": "Smart Job Recommendation System in PyQt6 and Django; E-commerce customer churn predictor using Scikit-Learn and Pandas."
            }
        )

        # 4. Create Secondary Candidates for testing candidate ranking
        other_candidates = [
            {
                "username": "rohan_verma",
                "first_name": "Rohan",
                "last_name": "Verma",
                "email": "rohan.verma@example.com",
                "skills": "Python, Django, REST API, Git, SQL, OOP, PostgreSQL",
                "education": "B.Tech in Information Technology (Final Year)",
                "experience_years": 1.5,
                "preferred_role": "Junior Python Developer",
                "preferred_location": "Noida",
                "expected_salary": "₹5.5 - ₹7.0 LPA",
                "bio": "Backend software engineer skilled in Django, database schema design, and asynchronous API architectures."
            },
            {
                "username": "priya_singh",
                "first_name": "Priya",
                "last_name": "Singh",
                "email": "priya.singh@example.com",
                "skills": "React.js, JavaScript, HTML, CSS, Redux, TailwindCSS, TypeScript",
                "education": "B.Tech in Computer Science",
                "experience_years": 2.0,
                "preferred_role": "Frontend React Developer",
                "preferred_location": "Remote",
                "expected_salary": "₹7.0 - ₹9.0 LPA",
                "bio": "Frontend developer passionate about modern glassmorphic UIs, accessible web components, and reactive state management."
            },
            {
                "username": "ananya_patel",
                "first_name": "Ananya",
                "last_name": "Patel",
                "email": "ananya.patel@example.com",
                "skills": "SQL, Python, Excel, PowerBI, Tableau, Data Visualization, Statistics",
                "education": "B.Sc Statistics / Data Science",
                "experience_years": 1.0,
                "preferred_role": "Data Analyst",
                "preferred_location": "Delhi NCR",
                "expected_salary": "₹5.0 - ₹7.0 LPA",
                "bio": "Data analyst focused on building automated dashboards, business KPIs, and statistical correlation modeling."
            }
        ]

        for cand in other_candidates:
            u, c = User.objects.get_or_create(
                username=cand["username"],
                defaults={
                    "email": cand["email"],
                    "first_name": cand["first_name"],
                    "last_name": cand["last_name"],
                    "role": "candidate"
                }
            )
            if c:
                u.set_password("password123")
                u.save()
            CandidateProfile.objects.get_or_create(
                user=u,
                defaults={
                    "skills": cand["skills"],
                    "education": cand["education"],
                    "experience_years": cand["experience_years"],
                    "preferred_role": cand["preferred_role"],
                    "preferred_location": cand["preferred_location"],
                    "expected_salary": cand["expected_salary"],
                    "bio": cand["bio"]
                }
            )

        # 5. Populate Seed Jobs
        created_jobs = []
        for j_data in SEED_JOBS:
            job, _ = Job.objects.get_or_create(
                title=j_data["title"],
                company=j_data["company"],
                defaults={
                    "recruiter": recruiter_user,
                    "category": j_data["category"],
                    "location": j_data["location"],
                    "salary_range": j_data["salary_range"],
                    "experience_required": j_data["experience_required"],
                    "employment_type": j_data["employment_type"],
                    "required_skills": j_data["required_skills"],
                    "preferred_skills": j_data.get("preferred_skills", ""),
                    "description": j_data["description"],
                    "is_active": True,
                    "application_deadline": datetime.date.today() + datetime.timedelta(days=45)
                }
            )
            created_jobs.append(job)

        self.stdout.write(self.style.SUCCESS(f"Populated {len(created_jobs)} core tech job listings."))

        # 6. Seed Sample Applications and Saved Jobs
        if created_jobs:
            # Aarav applied to Junior Python Developer (TechNova)
            app1, _ = JobApplication.objects.get_or_create(
                job=created_jobs[0],
                candidate=aarav_user,
                defaults={
                    "status": "applied",
                    "match_score_snapshot": 44.5,
                    "cover_letter": "I am eager to contribute my Python and SQL skills to TechNova Solutions as a Junior Python Developer."
                }
            )
            # Rohan applied to Junior Python Developer (TechNova)
            app2, _ = JobApplication.objects.get_or_create(
                job=created_jobs[0],
                candidate=User.objects.get(username="rohan_verma"),
                defaults={
                    "status": "shortlisted",
                    "match_score_snapshot": 88.5,
                    "cover_letter": "I possess hands-on Django and PostgreSQL experience and would love to interview for this role."
                }
            )
            # Priya applied to Frontend React Developer
            app3, _ = JobApplication.objects.get_or_create(
                job=created_jobs[2],
                candidate=User.objects.get(username="priya_singh"),
                defaults={
                    "status": "under_review",
                    "match_score_snapshot": 84.2,
                    "cover_letter": "Excited to bring my modern React and TailwindCSS expertise to PixelCraft Studios."
                }
            )

            # Saved Job for Aarav
            SavedJob.objects.get_or_create(
                user=aarav_user,
                job=created_jobs[1]  # Machine Learning Engineer at DataMind
            )

        self.stdout.write(self.style.SUCCESS("Successfully seeded demonstration data!"))
        self.stdout.write(self.style.NOTICE("Logins available:"))
        self.stdout.write(self.style.NOTICE("  Admin:      'admin' / 'admin123'"))
        self.stdout.write(self.style.NOTICE("  Recruiter:  'recruiter_demo' / 'password123'"))
        self.stdout.write(self.style.NOTICE("  Candidate:  'aarav_candidate' / 'password123'"))
