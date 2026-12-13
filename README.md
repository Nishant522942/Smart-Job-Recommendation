# Smart Job Recommendation System AI 🎯

> **A Full-Stack, AI-Powered Career Technology Platform featuring Hybrid Multi-Criteria Machine Learning, Google Gemini Generative AI, PyMuPDF Resume Extraction, and Modern Glassmorphic Web UI.**  
> *College Mini Project & Enterprise-Ready Architecture | B.Tech Computer Science & Engineering*

---

## 📌 Executive Overview

Conventional employment portals often rely on rigid, keyword-only search queries that miss qualified candidates due to minor differences in phrasing, lack personalized ranking feeds, and inundate technical recruiters with screening fatigue.

The **Smart Job Recommendation System AI** transforms this paradigm by providing an explainable, candidate-centric talent matching platform. It bridges foundational machine learning theory with production-grade web software engineering:
1. **Mathematical Composite Matching**: Preserves the verified Slide 7 multi-criteria algorithm fusing **deterministic skill overlap (50%)**, **Scikit-Learn TF-IDF vector cosine similarity (35%)**, and **regional location clustering (15%)**.
2. **Complementary Generative AI (Google Gemini)**: Enhances candidate preparation through **Interactive Career Copilot Chatbot**, **Mock Interview Simulator & Numerical Answer Scorer (out of 10)**, **Resume STAR-Method Rewriter (Google X-Y-Z formula)**, **AI Match Explanations**, **PDF Resume Summarization & Skill Sync**, and **4-Stage Skill-Gap Learning Roadmaps**.
3. **Role-Based Web Platform**: Built on **Django 5 / 6**, **Django REST Framework**, and **SQLite3**, offering decoupled dashboards and security protections for **Candidates / Job Seekers** and **Recruiters / Employers**.
4. **Bento Grid & Spatial UI Design System**: Features a streamlined two-state theme toggle: **Mobile OLED Dark Mode** (pitch black `#000000` with subtle, tasteful neon mint accents `#00FF9D`) and **Clean Light Mode** (high-contrast frosted pearl with crisp typography and zero camouflaged tags).

---

## 🏛️ System Architecture

```mermaid
flowchart TD
    subgraph Client [Frontend UI Layer - Bootstrap 5 & Dynamic Glassmorphism]
        A1[Candidate Web Dashboard]
        A2[Recruiter Management Portal]
        A3[Public Job Discovery & Filtering]
        A4[Explainable AI Modals & Widgets]
    end

    subgraph Backend [Django Web Application Server]
        B1[URL Routing & Middleware]
        B2[Django Views & Template Engine]
        B3[Django REST Framework API]
        B4[Role-Based Access Control]
    end

    subgraph Services [Application Core Services Layer]
        C1[Recommendation Service - Scikit-Learn TF-IDF & Cosine Math]
        C2[Gemini AI Service - google-genai SDK]
        C3[Resume Service - PyMuPDF Text Extraction]
    end

    subgraph Data [Data Persistence Layer - SQLite / PostgreSQL]
        D1[(CustomUser & Role Auth)]
        D2[(CandidateProfile & RecruiterProfile)]
        D3[(Jobs & Categories)]
        D4[(Applications & Pipeline)]
        D5[(AI Interaction Cache)]
    end

    Client --> Backend
    Backend --> Services
    Backend --> Data
    Services --> Data
```

---

## 🚀 Key Features

### 1. 👥 Role-Based Authentication & Permissions
- **Candidate Registration & Login**: Captures candidate profile, skills, education, target role, and location preferences.
- **Recruiter Registration & Login**: Onboards hiring managers and company talent acquisition teams.
- **Object-Level Ownership Security**:
  - Recruiters can **only** edit, close, or delete job requisitions they own.
  - Recruiters can **only** inspect applicants for their own jobs.
  - Candidates can **only** access and withdraw their own applications and private resumes.
  - Server-side role enforcement prevents privilege escalation or unauthorized ID tampering.

### 2. 🎯 Core Recommendation Engine (PPT Slide 7 Formula)
The core scoring engine calculates candidate-job compatibility using the weighted mathematical model:

$$\text{match\_score} = (\text{skills\_overlap} \times 0.50) + (\text{cosine\_similarity} \times 0.35) + (\text{location\_match} \times 0.15)$$

- **Deterministic Skill Overlap (50%)**:
  - Delimiter splitting across commas, semicolons, and pipes.
  - Canonical synonym mapping (`ml` $\to$ `machine learning`, `react` $\to$ `react.js`, `js` $\to$ `javascript`, `postgres` $\to$ `postgresql`, etc.).
  - Substring containment affinity (e.g. matching `sql` with `postgresql`).
- **TF-IDF & Cosine Similarity (35%)**:
  - Constructs unigram and bigram vocabulary (`ngram_range=(1, 2)`) with English stopword elimination.
  - Generates $L_2$-normalized sparse vectors for candidate profile (role, skills, bio, education) and job description.
  - Computes pairwise cosine angular similarity with sub-millisecond execution.
  - Includes pure-Python mathematical fallback if external libraries are unavailable.
- **Geographic Proximity (15%)**:
  - $1.0$ (100%): Exact city match or Remote/Flexible opening.
  - $0.85$ (85%): National Capital Region (NCR) metropolitan transit cluster (Noida, Greater Noida, Delhi, Gurugram, Ghaziabad, Faridabad).
  - $1.0$ (100%): Bengaluru / Bangalore municipal equivalence.
  - $0.10$ (10%): Inter-city relocation required.
- **Dynamic Weights Sensitivity Tuner**: Interactive sliders allow viva examiners to adjust weights live (e.g., 70% Skills, 20% TF-IDF, 10% Location) to observe real-time feed re-ranking.

### 3. 🤖 Four AI-Powered Features (Google Gemini API)
Built via Google's official `google-genai` SDK (`gemini-2.5-flash` or `gemini-1.5-flash`), with offline rule-based fallbacks ensuring zero crashes when offline or when quotas are exhausted:

1. **AI Match Explanations**: Translates the mathematical compatibility score into clear natural language, detailing why the position aligns, which skills match, critical missing requirements, and actionable improvement steps.
2. **PDF Resume Summarization & Skill Sync**: Validates PDF file type and size ($\le 5\text{MB}$), extracts raw layout text using **PyMuPDF**, generates structured executive summaries, and lets candidates sync newly detected skills to their profile with one click.
3. **Personalized Interview Preparation**: Synthesizes the candidate's skills and the specific job requirements to generate 5-6 role-tailored technical, architectural, project, and behavioral questions with suggested answer outlines and revision topics.
4. **Personalized Learning Paths & Skill Gap Roadmaps**: Evaluates missing technical requirements and generates an ordered 4-stage project roadmap with practical exercises, GitHub portfolio project ideas, and estimated timelines.

### 4. 💼 Recruiter Talent Portal & Analytics
- **Live Recruitment Analytics**: Real-time KPI counters for Total Jobs, Published/Active Openings, Total Applications Received, Shortlisted Candidates, and Hired Candidates.
- **Requisition Management**: Full CRUD interface for corporate tech openings with category tags, salary ranges, experience brackets, and application deadlines.
- **Candidate Compatibility Ranking**: Automatically ranks applicants for any job using the recommendation engine, surfacing matched vs missing skills to assist human recruiters in making fair, informed hiring decisions.
- **Controlled Status Transitions**: `Applied` $\to$ `Under Review` $\to$ `Shortlisted` $\to$ `Interview` $\to$ `Selected` / `Rejected`.

### 5. 🎨 Glassmorphic SaaS UI & Dynamic Theming
- Translucent frosted glass card layering (`rgba` with backdrop blur), subtle 1px refraction borders, and smooth corner geometry.
- 4 runtime-switchable theme palettes with local storage persistence:
  - **Cyber Glass (Aurora Dark)**: Deep obsidian canvas with neon indigo and cyan accents.
  - **Midnight Pacific (Deep Ocean)**: Navy oceanic canvas with electric sky blue and mint highlights.
  - **Amethyst Neon (Purple Velvet)**: Plum velvet canvas with neon violet and fuchsia accents.
  - **Frosted Pearl (Light Glass)**: Clean frosted cloud canvas with dark slate typography.

---

## 💻 Technology Stack

| Component | Technology | Version / Specification |
| :--- | :--- | :--- |
| **Backend Framework** | Django | 5.x / 6.x (Python 3.10+) |
| **API Framework** | Django REST Framework (DRF) | 3.15+ |
| **Database** | SQLite3 | Embedded ACID-compliant relational DB |
| **Machine Learning** | Scikit-Learn, NumPy | `TfidfVectorizer`, `cosine_similarity` |
| **Generative AI** | Google GenAI SDK | `google-genai` (`gemini-2.5-flash`) |
| **PDF Processing** | PyMuPDF | Fast layout-aware text extraction |
| **Frontend** | HTML5, CSS3, JavaScript, Bootstrap 5 | Glassmorphism, Bootstrap Icons |
| **Configuration** | Python-Dotenv | Secure `.env` environment variables |

---

## 📂 Project Directory Structure

```text
smart job recommendation/
├── .env                              # Local environment secrets (API keys, debug flag)
├── .env.example                      # Template environment file
├── .gitignore                        # Git ignore file
├── db.sqlite3                        # Relational database (auto-created via migrations)
├── manage.py                         # Django administrative CLI
├── requirements.txt                  # Dependency specifications
├── README.md                         # Project documentation and user manual
│
├── smart_job_rec/                    # Django Core Configuration
│   ├── settings.py                   # App config, DB, auth, DRF, and Gemini settings
│   ├── urls.py                       # Root URL dispatcher
│   ├── wsgi.py                       # WSGI entrypoint for web servers
│   └── asgi.py                       # ASGI entrypoint
│
├── jobs_portal/                      # Core Web Application
│   ├── models.py                     # CustomUser, CandidateProfile, RecruiterProfile,
│   │                                 # Job, JobApplication, SavedJob, AIInteraction
│   ├── forms.py                      # Candidate & Recruiter forms with validation
│   ├── views.py                      # Role-based views (candidate, recruiter, public)
│   ├── api_views.py                  # Django REST Framework API endpoints
│   ├── serializers.py                # DRF ModelSerializers
│   ├── urls.py                       # Application route definitions
│   ├── admin.py                      # Django Admin model registrations
│   ├── context_processors.py         # Global template variables (theme, roles, API status)
│   ├── tests.py                      # 32 automated unit and integration tests
│   └── management/
│       └── commands/
│           └── seed_data.py          # Seed command populating 15 tech jobs & demo users
│
├── services/                         # Decoupled Business Logic & AI Layer
│   ├── recommendation_service.py     # Slide 7 formula, candidate & recruiter ranking
│   ├── gemini_service.py             # Google Gemini GenAI SDK (Chat Copilot, Interview Scorer, Resume Rewriter)
│   └── resume_service.py             # PyMuPDF text parsing & heuristic skill extractor
│
├── templates/                        # Responsive Django Templates
│   ├── base.html                     # Main glassmorphic layout, nav, theme selector
│   ├── auth/                         # Login, Candidate Register, Recruiter Register
│   ├── jobs/                         # Home landing, Job Discovery, Job Details
│   ├── candidate/                    # Dashboard, Profile Builder, Recommendations, Copilot,
│   │                                 # Resume Parser, Interview Prep, Learning Path
│   └── recruiter/                    # Dashboard, Job Management, Applicant Evaluation
│
├── static/                           # Static Assets
│   ├── css/theme.css                 # Bento Grid & Spatial UI styling (OLED Black + Light)
│   └── js/main.js                    # Dynamic slider filters, presets, theme switcher
│
├── media/                            # User Media Storage
│   └── resumes/                      # Secure directory for uploaded PDF resumes
│
└── db.sqlite3                        # Relational SQLite Database (Migratable to PostgreSQL)
```

> [!NOTE]
> All legacy PyQt6 desktop files (`app.py`, `database.py`, `styles.py`, `test_gui.py`, `run.bat`) have been safely removed to eliminate clutter. The full recommendation engine mathematics and synonym clustering are now cleanly consolidated into `services/recommendation_service.py`.

---

## 🛠️ Local Setup & Hosting Instructions

### Step 1: Clone or Navigate to the Project
```bash
cd "smart job recommendation"
```

### Step 2: Create and Activate a Python Virtual Environment
```bash
# On macOS / Linux:
python3 -m venv .venv
source .venv/bin/activate

# On Windows:
python -m venv .venv
.venv\Scripts\activate
```

### Step 3: Install Required Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables
Copy the `.env.example` file to create `.env`:
```bash
cp .env.example .env
```
Open `.env` in any text editor. You can optionally add your Google Gemini API key:
```env
SECRET_KEY=django-insecure-smart-job-rec-demo-local-secret-key-2026
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost,testserver

# Google Gemini AI API Key (Optional)
# Get a free key from Google AI Studio: https://aistudio.google.com/
GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.5-flash
```
> [!NOTE]
> If `GEMINI_API_KEY` is left blank, the application will automatically run in **High-Fidelity Deterministic Fallback Mode**. All recommendation scoring, resume parsing, interview preparation, and learning roadmap features will work seamlessly without crashing!

### Step 5: Apply Database Migrations
```bash
python manage.py migrate
```

### Step 6: Seed Demonstration Data
Populates 15 realistic corporate technical job postings, pre-configured candidate presets, a demo recruiter, and active application pipelines:
```bash
python manage.py seed_data
```

### Step 7: (Optional) Create a Custom Superuser
```bash
python manage.py createsuperuser
```
*(Or use the default pre-seeded administrator: `admin` / `admin123`)*

### Step 8: Start the Local Development Server
```bash
python manage.py runserver
```

### Step 9: Open the Application in Your Web Browser
Open your browser and navigate to:
```text
http://127.0.0.1:8000/
```

---

## 🔑 Pre-Seeded Demonstration Accounts

For effortless college submission demonstrations and viva evaluations, three distinct accounts are pre-seeded:

| Role | Username | Password | Profile Highlights |
| :--- | :--- | :--- | :--- |
| **Candidate / Student** | `aarav_candidate` | `password123` | B.Tech CSE II Year, Python, ML, SQL, Git, Pandas |
| **Recruiter / Employer** | `recruiter_demo` | `password123` | TechNova Solutions, Lead Technical Recruiter |
| **System Administrator** | `admin` | `admin123` | Superuser with full Django Admin console access |

*(You can also click the quick-login chips on the login page to fill credentials instantly!)*

---

## 🧪 Automated Testing Suite

The project includes an automated test suite comprising **26 test cases** covering Authentication, Job Management, Applications, Recommendation Engine, AI Fallbacks, and Django REST Framework APIs.

To execute the test suite:
```bash
python manage.py test
```

### Test Coverage Summary:
- `AuthenticationTests` (4 tests): Candidate registration, Recruiter registration, Login/Logout, Role-based route protection.
- `JobManagementTests` (3 tests): Job creation, Owner job editing, Prevention of unauthorized job modifications.
- `ApplicationTests` (3 tests): Application submission, Duplicate application prevention, Recruiter status update authorization.
- `RecommendationEngineTests` (4 tests): Mathematical Slide 7 scoring, Canonical skill synonyms, NCR metropolitan clustering, Empty profile edge cases.
- `AIServiceTests` (3 tests): Offline fallback, Mocked Gemini API responses, Quota exhaustion / timeout recovery.
- `ResumeProcessingTests` (4 tests): Valid PDF extraction via PyMuPDF, Invalid extension rejection, File size limit ($>5\text{MB}$) enforcement, Corrupt document handling.
- `RestAPITests` (5 tests): Job listing endpoint, Candidate recommendations endpoint, Application submission endpoint, Recruiter applicant view, AI match explanation endpoint.

---

## 🌐 Django REST Framework API Endpoints

| Category | Method | Endpoint | Description |
| :--- | :--- | :--- | :--- |
| **Auth** | `POST` | `/api/auth/register/` | Register new candidate or recruiter |
| **Auth** | `POST` | `/api/auth/login/` | Obtain session / authenticate user |
| **Auth** | `POST` | `/api/auth/logout/` | End user session |
| **Jobs** | `GET` | `/api/jobs/` | List active jobs with optional filtering |
| **Jobs** | `POST` | `/api/jobs/` | Post a new job (Recruiter only) |
| **Jobs** | `GET` | `/api/jobs/<id>/` | Retrieve job details |
| **Jobs** | `PATCH` | `/api/jobs/<id>/` | Edit job requisition (Owner only) |
| **Jobs** | `DELETE`| `/api/jobs/<id>/` | Delete job requisition (Owner only) |
| **Recommender**| `GET` | `/api/recommendations/`| Get ranked jobs for authenticated candidate |
| **Recommender**| `GET` | `/api/jobs/<id>/match/`| Calculate compatibility score for candidate |
| **Applications**| `POST`| `/api/jobs/<id>/apply/`| Submit application with score snapshot |
| **Applications**| `GET` | `/api/applications/` | List candidate's applied jobs |
| **Applications**| `GET` | `/api/jobs/<id>/applicants/`| Ranked applicant list for recruiter |
| **Applications**| `PATCH`| `/api/applications/<id>/status/`| Update applicant status (Shortlist/Reject) |
| **AI Tools** | `POST` | `/api/ai/explain-match/`| AI explanation of job compatibility |
| **AI Tools** | `POST` | `/api/ai/summarize-resume/`| Extract and structure PDF resume text |
| **AI Tools** | `POST` | `/api/ai/interview-prep/`| Generate role-specific interview questions |
| **AI Tools** | `POST` | `/api/ai/learning-path/` | Generate 4-stage skill-gap project roadmap |

---

## 🛡️ Security, Privacy & Compliance

- **Cross-Site Request Forgery (CSRF)**: Enforced across all state-altering POST/PUT/DELETE forms and views.
- **Role Isolation & Object Ownership**: Backend validation guarantees recruiters cannot modify listings owned by others, and candidates cannot view another candidate's private resume or status.
- **Sanitized AI Inputs**: Uploaded resume text is treated strictly as untrusted user content, preventing prompt injection attacks.
- **File Upload Safeguards**: Resumes are validated against `.pdf` magic bytes and a strict 5MB size ceiling.
- **Local Data Privacy**: Stored resumes can be deleted permanently by the candidate at any time with a single click.

---

## 🔮 Future Roadmap & Production Deployment

1. **Database Migration to PostgreSQL**: The schema uses standard Django ORM field definitions and constraints, allowing easy migration to AWS RDS PostgreSQL or Supabase by updating the `DATABASES` setting.
2. **Production Web Server**: Run behind **Gunicorn** or **Uvicorn** with an **Nginx** reverse proxy and SSL termination.
3. **Cloud Resume Storage**: Offload local media uploads to AWS S3 or Google Cloud Storage using `django-storages`.
4. **Live Scraper Integration**: Ingest real-time corporate tech listings via scheduled Celery workers and official job APIs (Adzuna / RapidAPI).

---

## 📜 Academic Attribution

- **Institution**: Department of Computer Science & Engineering, G. L. Bajaj Institute of Technology & Management, Greater Noida
- **Affiliation**: Dr. A.P.J. Abdul Kalam Technical University (AKTU), Lucknow
- **Curriculum Level**: B.Tech II Year Mini Project (Academic Session 2025–2026)
- **Domain**: Artificial Intelligence / Career Tech / Full-Stack Web Engineering
