from __future__ import annotations

import json
from pathlib import Path

import pdfplumber
from docx import Document

from jb_search.utils.llm import ask_llm
from jb_search.models import ResumeProfile


def _extract_text_pdf(path: Path) -> str:
    with pdfplumber.open(path) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages)


def _extract_text_docx(path: Path) -> str:
    doc = Document(str(path))
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def extract_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return _extract_text_pdf(path)
    if suffix in (".docx", ".doc"):
        return _extract_text_docx(path)
    raise ValueError(f"Unsupported file type: {suffix}")


_ANALYSIS_PROMPT = """\
You are a resume parser. Extract structured information from the resume text below.
Return ONLY valid JSON matching this schema — no markdown, no explanation:

{{
  "name": "string",
  "email": "string",
  "phone": "string",
  "skills": ["string"],
  "experience": [
    {{
      "company": "string",
      "role": "string",
      "start_date": "string",
      "end_date": "string or null",
      "responsibilities": ["string"]
    }}
  ],
  "education": [
    {{
      "institution": "string",
      "degree": "string",
      "field": "string or null",
      "year": "integer or null"
    }}
  ],
  "certifications": ["string"],
  "target_roles": ["string"],
  "experience_years": "float"
}}

IMPORTANT: 
- target_roles: Extract job titles from the resume (from current role, desired roles, or infer from experience). Examples: ["Software Engineer", "Python Developer", "DevOps Engineer"]. If no explicit job titles found, infer 2-3 job titles that match their background.
- experience_years: Total years of professional experience (calculate from dates if possible).

Resume text:
{resume_text}
"""


def _strip_json_fences(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1]
        raw = raw.rsplit("```", 1)[0]
    return raw.strip()


def analyse_resume(path: Path) -> ResumeProfile:
    text = extract_text(path)
    prompt = _ANALYSIS_PROMPT.format(resume_text=text)
    raw = ask_llm(prompt)
    cleaned = _strip_json_fences(raw)
    if not cleaned:
        raise ValueError("LLM returned an empty response for resume analysis")
    data = json.loads(cleaned)
    return ResumeProfile(**data)
