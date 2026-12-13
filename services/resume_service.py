"""
Resume Processing Service
Extracts text from PDF resumes using PyMuPDF and normalizes extracted candidate data.
"""

import os
import re
import pymupdf
from typing import Dict, Any, List

MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB


def validate_pdf_resume(uploaded_file) -> Dict[str, Any]:
    """
    Validates file extension and size.
    Returns {'valid': bool, 'error': str}
    """
    if not uploaded_file:
        return {"valid": False, "error": "No file uploaded."}

    # Check file name extension
    name = getattr(uploaded_file, "name", "")
    if not name.lower().endswith(".pdf"):
        return {"valid": False, "error": "Only PDF files are supported. Please upload a .pdf resume."}

    # Check file size
    size = getattr(uploaded_file, "size", 0)
    if size > MAX_FILE_SIZE_BYTES:
        return {"valid": False, "error": f"File size exceeds the 5MB limit ({round(size / (1024*1024), 2)}MB)."}

    if size == 0:
        return {"valid": False, "error": "The uploaded file is empty (0 bytes)."}

    return {"valid": True, "error": None}


def extract_text_from_pdf(file_path_or_bytes) -> Dict[str, Any]:
    """
    Extracts text from a PDF file using PyMuPDF.
    Handles file paths or in-memory byte buffers.
    Detects scanned or empty PDFs.
    """
    doc = None
    try:
        if isinstance(file_path_or_bytes, (str, os.PathLike)):
            if not os.path.exists(file_path_or_bytes):
                return {"success": False, "text": "", "error": "File does not exist."}
            doc = pymupdf.open(file_path_or_bytes)
        else:
            # File-like object or bytes
            if hasattr(file_path_or_bytes, "read"):
                file_bytes = file_path_or_bytes.read()
                if hasattr(file_path_or_bytes, "seek"):
                    file_path_or_bytes.seek(0)
            else:
                file_bytes = file_path_or_bytes
            doc = pymupdf.open(stream=file_bytes, filetype="pdf")

        if doc.page_count == 0:
            return {"success": False, "text": "", "error": "PDF has no pages."}

        full_text = []
        for page_num in range(doc.page_count):
            page = doc.load_page(page_num)
            page_text = page.get_text("text")
            if page_text:
                full_text.append(page_text.strip())

        extracted_text = "\n\n".join(full_text).strip()

        # Check if text is too sparse (indicating scanned/image-only PDF)
        if len(extracted_text) < 30:
            return {
                "success": False,
                "text": extracted_text,
                "error": "The PDF appears to be a scanned image or contains insufficient selectable text. Please upload a text-based PDF."
            }

        return {
            "success": True,
            "text": extracted_text,
            "page_count": doc.page_count,
            "error": None
        }

    except pymupdf.FileDataError:
        return {"success": False, "text": "", "error": "Corrupt or invalid PDF file format."}
    except Exception as e:
        return {"success": False, "text": "", "error": f"Failed to extract PDF text: {str(e)}"}
    finally:
        if doc is not None:
            doc.close()


def extract_skills_heuristic(text: str) -> List[str]:
    """
    Rule-based skill extractor heuristic for fallback or instant offline parsing.
    Scans extracted resume text against common technology keywords.
    """
    common_skills = [
        "python", "django", "flask", "fastapi", "react", "react.js", "javascript",
        "typescript", "node.js", "nodejs", "html", "css", "sql", "postgresql",
        "mysql", "mongodb", "docker", "kubernetes", "aws", "azure", "git",
        "machine learning", "deep learning", "pytorch", "tensorflow", "scikit-learn",
        "pandas", "numpy", "powerbi", "tableau", "excel", "linux", "c++", "java",
        "spring boot", "rest api", "graphql", "redis", "kafka", "flutter", "dart",
        "android", "nlp", "llm", "tailwind", "bootstrap", "ci/cd", "terraform", "figma"
    ]

    text_lower = text.lower()
    found_skills = []

    for skill in common_skills:
        # Match as whole word / token boundary
        pattern = r"(?:\b|_)" + re.escape(skill) + r"(?:\b|_)"
        if re.search(pattern, text_lower):
            found_skills.append(skill.title() if not skill.startswith(("c++", "ci/cd")) else skill.upper())

    return list(dict.fromkeys(found_skills))
