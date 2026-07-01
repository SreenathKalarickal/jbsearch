# jb-search — Product Specification

## Overview

An agentic Python application that automates job discovery and application on job portals (Naukri, LinkedIn, Workday) based on an uploaded resume.

---

## Modules

### 1. Resume Ingestion & Analysis

**Input formats accepted:**
- PDF (`.pdf`)
- Word Document (`.docx`)

**Parsed fields:**
- Full name, contact info
- Skills (technical + soft)
- Work experience (company, role, duration, responsibilities)
- Education (degree, institution, year)
- Certifications, projects

**Output:**
- Structured resume profile (JSON)
- Derived job titles / keywords for search

---

### 2. Job Discovery

**Supported portals:**
- Naukri
- LinkedIn

**Process:**
1. Use extracted skills and job titles from resume to query portals
2. Fetch job listings that match the profile
3. Score and rank matches by relevance

**Displayed fields per job listing:**
- Job title
- Company name
- Location
- Experience required
- Match score (%)
- Job URL

---

### 3. User Approval Flow

- Present matched jobs in a list with **checkbox selection** UI
- User selects jobs to apply to
- Confirmation step before proceeding with applications

---

### 4. Application Tracking

All applied jobs are saved to an **Applied Jobs** store (local DB / JSON file).

**Fields tracked:**
| Field         | Description                        |
|---------------|------------------------------------|
| Company Name  | Name of the hiring company         |
| Job Role      | Position title                     |
| Applied Date  | Timestamp of application           |
| Portal        | Source portal (Naukri / LinkedIn / Workday) |
| Job URL       | Link to the original listing       |
| Status        | Applied / Failed / Pending Review  |

---

### 5. Workday Portal Integration

**Input from user:**
- Job listing URL (Workday-hosted job page)
- Resume (PDF or DOCX)
- Username and password (for account creation or login)

**Agent behavior:**
1. Open the Workday job URL using Playwright
2. Navigate to the sign-in page
3. **Account detection:**
   - Enter the provided email/username into the sign-in form
   - If Workday reports "account not found" / "no account with this email" → proceed to account creation
   - If the password field appears / Workday recognises the email → proceed to login
4. **If existing account → Login flow:**
   - Enter password and sign in
   - Handle MFA or CAPTCHA prompts if present (pause and ask user to resolve)
5. **If no account → Registration flow:**
   - Navigate to "Create Account" page
   - Fill registration form using resume data (name, email, phone)
   - Set password as provided by user
   - Verify email if Workday requires it (pause and notify user to check inbox)
6. After successful login / account creation, navigate to the job application form
7. Auto-fill all application fields from parsed resume:
   - Personal details
   - Work experience
   - Education
   - Skills
   - Resume file upload
8. Present filled form summary to user for **review and approval**
9. On approval, submit the application
10. Log the job to Applied Jobs store

**Account detection logic (pseudo-code):**
```
enter email on sign-in page
if "no account found" message appears:
    → create_account(email, password, resume_profile)
else if password field appears:
    → login(email, password)
```

---

## Tech Stack (Proposed)

All components are **100% open-source** (MIT / Apache 2.0 / BSD licenses).

| Component                   | Tool / Library                         | License      |
|-----------------------------|----------------------------------------|--------------|
| Resume parsing (PDF)        | `pdfplumber`                           | MIT          |
| Resume parsing (DOCX)       | `python-docx`                          | MIT          |
| LLM for resume analysis     | `ollama` + `llama3` / `mistral`        | MIT / Apache |
| LLM orchestration           | `langchain` (community edition)        | MIT          |
| Job search (LinkedIn)       | `linkedin-jobs-scraper`                | MIT          |
| Job search (Naukri)         | Playwright + `beautifulsoup4`          | Apache / MIT |
| Browser automation          | `playwright` (Microsoft, open-source)  | Apache 2.0   |
| TUI / checkbox interface    | `textual`                              | MIT          |
| Terminal output             | `rich`                                 | MIT          |
| Applied jobs storage        | SQLite via `sqlite3` (stdlib)          | Public domain|
| ORM                         | `peewee`                               | MIT          |
| Config / secrets            | `python-dotenv`                        | BSD          |
| HTTP requests               | `httpx`                                | BSD          |
| HTML parsing                | `beautifulsoup4` + `lxml`              | MIT / BSD    |
| Data validation             | `pydantic`                             | MIT          |

### LLM Setup (Local, No API Key Required)

Uses **Ollama** to run LLMs locally on the user's machine — no cloud calls, no cost, no data sent externally.

```
Recommended models:
- llama3.2        (fast, general purpose — resume parsing, job matching)
- mistral         (alternative, strong instruction following)
- nomic-embed-text (embeddings for semantic job matching)
```

**Install:** `curl -fsSL https://ollama.com/install.sh | sh && ollama pull llama3.2`

---

## User Flows

### Flow A — Naukri / LinkedIn Auto-Apply

```
User uploads resume (PDF/DOCX)
    → Agent parses + analyses resume
    → Agent searches Naukri & LinkedIn
    → Agent presents matched jobs (checkbox list)
    → User selects jobs
    → Agent applies to selected jobs
    → Applied jobs logged to tracker
```

### Flow B — Workday Single Job Apply

```
User provides: Workday job URL + resume + email + password
    → Agent opens Workday sign-in page
    → Agent enters email
    ┌─ Account exists? ──────────────────────────────────┐
    │  YES → Agent logs in with password                 │
    │  NO  → Agent creates new account using             │
    │         resume data + provided password            │
    └────────────────────────────────────────────────────┘
    → Agent navigates to job application form
    → Agent auto-fills all fields from resume
    → Agent shows filled form summary to user
    → User approves → Agent submits
    → Job logged to Applied Jobs tracker
```

---

## Data Models

### ResumeProfile
```python
from pydantic import BaseModel

class ResumeProfile(BaseModel):
    name: str
    email: str
    phone: str
    skills: list[str]
    experience: list[WorkExperience]
    education: list[Education]
    certifications: list[str]
    target_roles: list[str]       # derived by local LLM
    experience_years: float       # derived
```

### JobListing
```python
class JobListing(BaseModel):
    title: str
    company: str
    location: str
    url: str
    portal: str                   # "naukri" | "linkedin" | "workday"
    match_score: float
    required_experience: str
    description: str
```

### AppliedJob
```python
class AppliedJob(BaseModel):
    company: str
    role: str
    applied_date: datetime
    portal: str
    job_url: str
    status: str                   # "applied" | "failed" | "pending"
```

### WorkdayCredentials
```python
from pydantic import SecretStr

class WorkdayCredentials(BaseModel):
    job_url: str
    username: str
    password: SecretStr           # never logged or serialised as plain text
    is_new_account: bool
```

---

## Security Considerations

- Credentials are **never stored to disk**; held in memory only for the session
- Resume files are processed locally; not uploaded to third-party services
- **All LLM inference runs locally via Ollama** — no data leaves the machine
- `.env` file excluded from version control via `.gitignore`

---

## Out of Scope (v1)

- OAuth-based LinkedIn login (use username/password only)
- Bulk Workday applications (one URL at a time)
- Email follow-up automation
- Resume editing / optimization suggestions
