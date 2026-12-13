"""
Recommendation Service
Preserves and integrates the core multi-criteria matching algorithm:
Formula (from Project Specification / Presentation Slide 7):
match_score = (skills_overlap * 0.50) + (cosine_similarity * 0.35) + (location_match * 0.15)
"""

import re
import math
from collections import Counter
from typing import List, Dict, Any, Optional, Tuple

# Try importing sklearn, but provide resilient built-in fallback
try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False


# Skill synonym mapping for deterministic skill parsing & overlap
SKILL_SYNONYMS = {
    # AI / ML / Data Science
    "ml": "machine learning",
    "ai": "artificial intelligence",
    "dl": "deep learning",
    "nlp": "natural language processing",
    "cv": "computer vision",
    "genai": "generative ai",
    "llm": "large language models",
    "llms": "large language models",
    "rl": "reinforcement learning",
    "sklearn": "scikit-learn",
    "scikitlearn": "scikit-learn",
    "tf": "tensorflow",
    "ds": "data science",
    "da": "data analytics",

    # Web & Programming Languages
    "py": "python",
    "js": "javascript",
    "ts": "typescript",
    "react": "react.js",
    "reactjs": "react.js",
    "node": "node.js",
    "nodejs": "node.js",
    "vue": "vue.js",
    "vuejs": "vue.js",
    "next": "next.js",
    "nextjs": "next.js",
    "angularjs": "angular",
    "cpp": "c++",
    "cplusplus": "c++",
    "csharp": "c#",
    "golang": "go",

    # Backend / Cloud / DevOps / Database
    "drf": "django rest framework",
    "aws": "amazon web services",
    "gcp": "google cloud platform",
    "k8s": "kubernetes",
    "k8": "kubernetes",
    "postgres": "postgresql",
    "pgsql": "postgresql",
    "mongo": "mongodb",
    "cicd": "ci/cd",
    "ci cd": "ci/cd",
    "rest": "rest api",
    "restful": "rest api",
    "rdbms": "relational database",
    "nosql": "nosql",

    # Roles & Design
    "sde": "software engineer",
    "swe": "software engineer",
    "fe": "frontend",
    "be": "backend",
    "fs": "full stack",
    "mle": "machine learning engineer",
    "dba": "database administrator",
    "ux": "user experience",
    "ui": "user interface"
}

# Regex patterns for free-text document normalization & dual-synonym expansion in TF-IDF
TEXT_SYNONYM_EXPANSIONS = [
    # AI / Machine Learning
    (r"\b(machine\s+learning|ml)\b", "machine learning ml"),
    (r"\b(deep\s+learning|dl)\b", "deep learning dl"),
    (r"\b(natural\s+language\s+processing|nlp)\b", "natural language processing nlp"),
    (r"\b(artificial\s+intelligence|ai)\b", "artificial intelligence ai"),
    (r"\b(computer\s+vision|cv)\b", "computer vision cv"),
    (r"\b(generative\s+ai|genai)\b", "generative ai genai"),
    (r"\b(large\s+language\s+models?|llms?)\b", "large language model llm"),
    (r"\b(scikit[\s\-_]*learn|sklearn)\b", "scikit-learn scikitlearn"),
    (r"\b(tensorflow|tf)\b", "tensorflow tf"),
    (r"\b(pytorch|torch)\b", "pytorch torch"),

    # Languages & Web Frameworks
    (r"\b(python|py)\b", "python py"),
    (r"\b(javascript|js)\b", "javascript js"),
    (r"\b(typescript|ts)\b", "typescript ts"),
    (r"\b(react(\.js|js)?)\b", "react reactjs react.js"),
    (r"\b(node(\.js|js)?)\b", "node nodejs node.js"),
    (r"\b(vue(\.js|js)?)\b", "vue vuejs vue.js"),
    (r"\b(next(\.js|js)?)\b", "next nextjs next.js"),
    (r"c\+\+", "cpp cplusplus"),
    (r"c#", "csharp"),
    (r"\.net\b", "dotnet"),
    (r"\b(golang|go\s+lang)\b", "go golang"),

    # Backend / Cloud / DB / DevOps
    (r"\b(django\s+rest\s+framework|drf)\b", "django rest framework drf"),
    (r"\b(amazon\s+web\s+services|aws)\b", "amazon web services aws"),
    (r"\b(google\s+cloud(\s+platform)?|gcp)\b", "google cloud platform gcp"),
    (r"\b(kubernetes|k8s)\b", "kubernetes k8s"),
    (r"\b(postgresql|postgres|pgsql)\b", "postgresql postgres"),
    (r"\b(mongodb|mongo)\b", "mongodb mongo"),
    (r"\b(ci[\s\-_/]*cd|continuous\s+integration)\b", "ci/cd cicd continuous integration"),
    (r"\b(restful|rest\s+api|rest\s+apis)\b", "rest api restful"),

    # Roles & Design
    (r"\b(software\s+(development\s+)?engineer|sde|swe)\b", "software engineer sde swe"),
    (r"\b(machine\s+learning\s+engineer|mle)\b", "machine learning engineer mle"),
    (r"\b(data\s+scientist|ds)\b", "data scientist ds"),
    (r"\b(data\s+analyst|da)\b", "data analyst da"),
    (r"\b(frontend|front[\s\-]+end|fe)\b", "frontend fe"),
    (r"\b(backend|back[\s\-]+end|be)\b", "backend be"),
    (r"\b(full[\s\-]+stack|fs)\b", "full stack fullstack fs"),
    (r"\b(user\s+experience|ux)\b", "user experience ux"),
    (r"\b(user\s+interface|ui)\b", "user interface ui"),
]


def normalize_text_for_tfidf(text: str) -> str:
    """
    Normalizes free-form text documents for TF-IDF vectorization:
    1. Converts to lowercase.
    2. Maps programming symbols (C++, C#, .NET) to standard alphabetic tokens so Scikit-Learn tokens preserve them.
    3. Performs dual-synonym expansion (acronym + full phrase) so 'ML' and 'Machine Learning' always intersect.
    """
    if not text:
        return ""
    t = str(text).lower()
    for pattern, expansion in TEXT_SYNONYM_EXPANSIONS:
        t = re.sub(pattern, expansion, t)
    return t

# NCR Metro cluster mapping for intelligent location matching
NCR_CITIES = {"delhi", "noida", "greater noida", "gurugram", "gurgaon", "delhi ncr", "ghaziabad", "faridabad"}


def normalize_skill(skill: str) -> str:
    """Normalizes skill string by stripping symbols and mapping canonical synonyms."""
    cleaned = skill.lower().strip()
    cleaned = re.sub(r"[^\w\s\.\+#]", "", cleaned)
    return SKILL_SYNONYMS.get(cleaned, cleaned)


def parse_skills(skill_text: str) -> list[str]:
    """Splits comma/delimiter-separated skill text into normalized, unique list of skills."""
    if not skill_text:
        return []
    parts = re.split(r"[,;|/]+", str(skill_text))
    cleaned = [normalize_skill(p) for p in parts if p.strip()]
    return list(dict.fromkeys(cleaned))  # preserve order & unique


def compute_skill_overlap(user_skills: list[str], job_skills: list[str]) -> Tuple[float, list[str], list[str]]:
    """
    Returns (overlap_ratio, matched_skills, missing_skills)
    Calculates exact and substring skill matches.
    """
    if not job_skills:
        return 1.0, [], []
    
    user_set = set(user_skills)
    matched = []
    missing = []
    
    for j_skill in job_skills:
        is_match = False
        if j_skill in user_set:
            is_match = True
        else:
            for u_skill in user_set:
                if (u_skill in j_skill or j_skill in u_skill) and len(u_skill) > 1 and len(j_skill) > 1:
                    is_match = True
                    break
        
        if is_match:
            matched.append(j_skill)
        else:
            missing.append(j_skill)
            
    overlap_score = len(matched) / len(job_skills)
    return overlap_score, matched, missing


def compute_location_match(user_location: str, job_location: str) -> float:
    """
    Calculates geographical compatibility:
    - Remote/Flexible: 1.0
    - Exact match / substring: 1.0
    - NCR Cluster (Delhi/Noida/Gurugram/etc.): 0.85
    - Bengaluru / Bangalore: 1.0
    - Different cities: 0.1 baseline
    """
    if not user_location or not job_location:
        return 0.5
    
    u_loc = str(user_location).lower().strip()
    j_loc = str(job_location).lower().strip()
    
    # Remote or Any location matches everything
    if "remote" in j_loc or "remote" in u_loc or "any" in u_loc or "flexible" in u_loc:
        return 1.0
        
    if u_loc == j_loc or u_loc in j_loc or j_loc in u_loc:
        return 1.0
        
    # NCR cluster
    if any(city in u_loc for city in NCR_CITIES) and any(city in j_loc for city in NCR_CITIES):
        return 0.85
        
    # Bengaluru / Bangalore
    if ("bengaluru" in u_loc or "bangalore" in u_loc) and ("bengaluru" in j_loc or "bangalore" in j_loc):
        return 1.0
        
    return 0.1  # small base value for different cities


def _pure_python_tfidf_cosine(user_text: str, job_texts: list[str]) -> list[float]:
    """Fallback TF-IDF and Cosine Similarity calculation without external libraries."""
    all_docs = [user_text] + job_texts
    tokenized = []
    for doc in all_docs:
        tokens = re.findall(r"\b\w{2,}\b", doc.lower())
        tokenized.append(tokens)
        
    # Document frequency
    df = Counter()
    for tokens in tokenized:
        unique_tokens = set(tokens)
        for token in unique_tokens:
            df[token] += 1
            
    num_docs = len(all_docs)
    idf = {token: math.log((1 + num_docs) / (1 + count)) + 1 for token, count in df.items()}
    
    # TF-IDF vectors
    vectors = []
    for tokens in tokenized:
        tf = Counter(tokens)
        total_tokens = len(tokens) or 1
        vec = {token: (count / total_tokens) * idf.get(token, 1.0) for token, count in tf.items()}
        vectors.append(vec)
        
    user_vec = vectors[0]
    user_norm = math.sqrt(sum(v ** 2 for v in user_vec.values())) or 1e-9
    
    similarities = []
    for job_vec in vectors[1:]:
        job_norm = math.sqrt(sum(v ** 2 for v in job_vec.values())) or 1e-9
        common = set(user_vec.keys()).intersection(job_vec.keys())
        dot = sum(user_vec[k] * job_vec[k] for k in common)
        sim = dot / (user_norm * job_norm)
        similarities.append(min(max(sim, 0.0), 1.0))
        
    return similarities


def compute_cosine_similarities(user_doc: str, job_docs: list[str]) -> list[float]:
    """
    Calculates cosine similarity with canonical text normalization and dual-synonym expansion.
    Uses Scikit-Learn TfidfVectorizer with sublinear_tf scaling, or built-in fallback.
    """
    if not job_docs:
        return []
    
    # Pre-normalize and expand keywords/acronyms for both query and corpus
    norm_user = normalize_text_for_tfidf(user_doc)
    norm_jobs = [normalize_text_for_tfidf(doc) for doc in job_docs]
    
    if SKLEARN_AVAILABLE:
        try:
            corpus = [norm_user] + norm_jobs
            vectorizer = TfidfVectorizer(
                stop_words="english",
                ngram_range=(1, 2),
                min_df=1,
                sublinear_tf=True
            )
            tfidf_matrix = vectorizer.fit_transform(corpus)
            user_vec = tfidf_matrix[0:1]
            job_vecs = tfidf_matrix[1:]
            sim_matrix = cosine_similarity(user_vec, job_vecs)[0]
            return [float(min(max(s, 0.0), 1.0)) for s in sim_matrix]
        except Exception:
            pass  # Fall back to pure python implementation
            
    return _pure_python_tfidf_cosine(norm_user, norm_jobs)


def rank_jobs_for_user(user: dict, jobs: list[dict], weights: dict = None) -> list[dict]:
    """
    Ranks job listings using the Slide 7 weighted formula:
    match_score = (skills_overlap * 0.50) + (cosine_similarity * 0.35) + (location_match * 0.15)
    """
    if weights is None:
        weights = {"skills": 0.50, "cosine": 0.35, "location": 0.15}
        
    if not jobs:
        return []
        
    user_skills = parse_skills(user.get("skills", ""))
    user_role = user.get("preferred_role", "")
    user_loc = user.get("preferred_location", "")
    user_bio = user.get("bio", "")
    user_edu = user.get("education", "")
    user_skills_text = user.get("skills", "")
    
    # Construct comprehensive semantic text for candidate profile
    # Repeating role and core skills once gives appropriate density against lengthy 500-word job descriptions
    user_doc = f"{user_role} {user_role} {user_skills_text} {user_skills_text} {user_bio} {user_edu}".strip()
    
    job_docs = []
    job_skills_parsed = []
    for j in jobs:
        j_skills = parse_skills(j.get("required_skills", ""))
        job_skills_parsed.append(j_skills)
        job_doc = f"{j.get('title', '')} {j.get('category', '')} {j.get('required_skills', '')} {j.get('description', '')}".strip()
        job_docs.append(job_doc)
        
    cosine_sims = compute_cosine_similarities(user_doc, job_docs)
    
    scored_results = []
    for idx, job in enumerate(jobs):
        j_skills = job_skills_parsed[idx]
        overlap_ratio, matched, missing = compute_skill_overlap(user_skills, j_skills)
        loc_score = compute_location_match(user_loc, job.get("location", ""))
        cos_score = cosine_sims[idx] if idx < len(cosine_sims) else 0.0
        
        # PPT Slide 7 formula:
        match_score = (
            (overlap_ratio * weights["skills"]) +
            (cos_score * weights["cosine"]) +
            (loc_score * weights["location"])
        )
        
        match_pct = round(min(max(match_score * 100, 0.0), 100.0), 1)
        
        # Explainability text
        explanation = (
            f"Skill Match: {round(overlap_ratio*100)}% ({len(matched)}/{len(j_skills)} skills) | "
            f"Content/TF-IDF Similarity: {round(cos_score*100)}% | "
            f"Location Fit: {round(loc_score*100)}%"
        )
        
        scored_results.append({
            "job": job,
            "match_score": match_pct,
            "skill_overlap_pct": round(overlap_ratio * 100, 1),
            "cosine_similarity_pct": round(cos_score * 100, 1),
            "location_match_pct": round(loc_score * 100, 1),
            "matched_skills": matched,
            "missing_skills": missing,
            "explanation": explanation
        })
        
    # Sort descending by match_score
    scored_results.sort(key=lambda item: item["match_score"], reverse=True)
    return scored_results


def rank_jobs_for_candidate(candidate_profile_or_dict, jobs_list: List[Dict[str, Any]], weights: Optional[Dict[str, float]] = None) -> List[Dict[str, Any]]:
    """
    Ranks a list of jobs against a candidate's profile using the hybrid content-based recommendation engine.
    Supports either CandidateProfile model instances or dictionary data.
    """
    if hasattr(candidate_profile_or_dict, "to_engine_dict"):
        user_dict = candidate_profile_or_dict.to_engine_dict()
    elif isinstance(candidate_profile_or_dict, dict):
        user_dict = candidate_profile_or_dict
    else:
        # CandidateProfile model instance fallback
        user_dict = {
            "name": getattr(candidate_profile_or_dict, "user", None) and candidate_profile_or_dict.user.username or "",
            "skills": getattr(candidate_profile_or_dict, "skills", ""),
            "education": getattr(candidate_profile_or_dict, "education", ""),
            "experience_years": getattr(candidate_profile_or_dict, "experience_years", 0.0),
            "preferred_role": getattr(candidate_profile_or_dict, "preferred_role", ""),
            "preferred_location": getattr(candidate_profile_or_dict, "preferred_location", ""),
            "expected_salary": getattr(candidate_profile_or_dict, "expected_salary", ""),
            "bio": getattr(candidate_profile_or_dict, "bio", ""),
        }

    # Format jobs list if they are Django Job model instances
    formatted_jobs = []
    for j in jobs_list:
        if hasattr(j, "to_engine_dict"):
            formatted_jobs.append(j.to_engine_dict())
        elif isinstance(j, dict):
            formatted_jobs.append(j)
        else:
            formatted_jobs.append({
                "id": getattr(j, "id", None),
                "title": getattr(j, "title", ""),
                "company": getattr(j, "company", ""),
                "category": getattr(j, "category", ""),
                "location": getattr(j, "location", ""),
                "salary_range": getattr(j, "salary_range", ""),
                "required_skills": getattr(j, "required_skills", ""),
                "preferred_skills": getattr(j, "preferred_skills", ""),
                "description": getattr(j, "description", ""),
            })

    return rank_jobs_for_user(user_dict, formatted_jobs, weights)


def evaluate_job_match(candidate_profile_or_dict, job_model_or_dict, weights: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
    """
    Computes detailed match scores between a single candidate and a single job opening.
    """
    if hasattr(job_model_or_dict, "to_engine_dict"):
        job_dict = job_model_or_dict.to_engine_dict()
    elif isinstance(job_model_or_dict, dict):
        job_dict = job_model_or_dict
    else:
        job_dict = {
            "id": getattr(job_model_or_dict, "id", None),
            "title": getattr(job_model_or_dict, "title", ""),
            "company": getattr(job_model_or_dict, "company", ""),
            "category": getattr(job_model_or_dict, "category", ""),
            "location": getattr(job_model_or_dict, "location", ""),
            "salary_range": getattr(job_model_or_dict, "salary_range", ""),
            "required_skills": getattr(job_model_or_dict, "required_skills", ""),
            "preferred_skills": getattr(job_model_or_dict, "preferred_skills", ""),
            "description": getattr(job_model_or_dict, "description", ""),
        }

    results = rank_jobs_for_candidate(candidate_profile_or_dict, [job_dict], weights)
    if results:
        return results[0]
    return {
        "job": job_dict,
        "match_score": 0.0,
        "skill_overlap_pct": 0.0,
        "cosine_similarity_pct": 0.0,
        "location_match_pct": 0.0,
        "matched_skills": [],
        "missing_skills": parse_skills(job_dict.get("required_skills", "")),
        "explanation": "No match calculation could be completed."
    }


def rank_applicants_for_job(job_model_or_dict, candidates_list: List[Any], weights: Optional[Dict[str, float]] = None) -> List[Dict[str, Any]]:
    """
    Reciprocal Recommender: Ranks multiple candidate applicants for a specific job posting.
    Returns ranked applicants sorted descending by match score.
    """
    ranked_applicants = []
    for cand in candidates_list:
        score_data = evaluate_job_match(cand, job_model_or_dict, weights)
        user_info = cand.to_engine_dict() if hasattr(cand, "to_engine_dict") else cand
        score_data["candidate"] = user_info
        score_data["candidate_instance"] = cand
        ranked_applicants.append(score_data)

    ranked_applicants.sort(key=lambda item: item["match_score"], reverse=True)
    return ranked_applicants
