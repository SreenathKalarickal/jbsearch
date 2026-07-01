# jb-search — Developer Documentation

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Architecture](#2-architecture)
3. [Project Structure](#3-project-structure)
4. [Setup & Installation](#4-setup--installation)
5. [Configuration](#5-configuration)
6. [Running the Application](#6-running-the-application)
7. [Backend — FastAPI](#7-backend--fastapi)
   - [API Endpoints](#api-endpoints)
   - [Request & Response Schemas](#request--response-schemas)
   - [Session State](#session-state)
8. [Frontend — React](#8-frontend--react)
   - [Pages](#pages)
   - [API Client](#api-client)
   - [Component Tree](#component-tree)
9. [Modules](#9-modules)
   - [models.py](#modelspy)
   - [parsers/resume_parser.py](#parsersresume_parserpy)
   - [utils/llm.py](#utilsllmpy)
   - [utils/matcher.py](#utilsmatcherpy)
   - [scrapers/linkedin_scraper.py](#scraperslinkedin_scraperpy)
   - [scrapers/naukri_scraper.py](#scrapersnaukri_scraperpy)
   - [tracker/db.py](#trackerdbpy)
   - [agents/workday_agent.py](#agentsworkday_agentpy)
10. [Data Models](#10-data-models)
11. [User Flows](#11-user-flows)
12. [Security](#12-security)
13. [Tech Stack](#13-tech-stack)
14. [Testing](#14-testing)
15. [Troubleshooting](#15-troubleshooting)

---

## 1. Project Overview

**jb-search** is a fully agentic job application assistant built in Python. It:

- Parses uploaded resumes (PDF or DOCX) using a **local LLM** (via Ollama — no cloud, no API key)
- Searches **Naukri** and **LinkedIn** for matching job listings
- Ranks results using **semantic embedding similarity**
- Lets the user select jobs via a checkbox UI, then logs applications to a local **SQLite** database
- Automates **Workday portal** job applications end-to-end using **Playwright** browser automation, including account detection (login vs. register), form filling, and a user review step before submitting

The web interface is a **React + Tailwind CSS** SPA served on port `5173`, communicating with a **FastAPI** backend on port `8000`.

---

## 2. Architecture

```
┌──────────────────────────────────────────────────────────┐
│                    Browser (React SPA)                   │
│  ┌─────────────┐ ┌──────────────────┐ ┌──────────────┐  │
│  │ Resume &    │ │  Workday Apply   │ │ Applied Jobs │  │
│  │ Jobs page   │ │  page            │ │ page         │  │
│  └──────┬──────┘ └────────┬─────────┘ └──────┬───────┘  │
│         │ axios           │                  │           │
└─────────┼─────────────────┼──────────────────┼───────────┘
          │ HTTP REST        │                  │
┌─────────▼─────────────────▼──────────────────▼───────────┐
│                FastAPI server (port 8000)                 │
│  POST /api/resume/analyse                                 │
│  POST /api/jobs/search                                    │
│  POST /api/jobs/apply                                     │
│  POST /api/workday/apply                                  │
│  GET  /api/tracker                                        │
└────┬─────────┬──────────────┬────────────────────────────┘
     │         │              │
┌────▼───┐ ┌───▼────┐  ┌──────▼──────────────────────────┐
│ Ollama │ │ SQLite │  │  Playwright (Chromium)           │
│ local  │ │ DB     │  │  Workday browser automation      │
│ LLM    │ │        │  └─────────────────────────────────┘
└────────┘ └────────┘
```

### Key design decisions

| Decision | Rationale |
|---|---|
| Local LLM via Ollama | Zero cost, zero data leakage — all inference stays on device |
| Embedding-based job matching | Semantic similarity is more accurate than keyword matching |
| In-memory session | Single-user tool; avoids auth complexity |
| Playwright headless=False for Workday | Allows user to manually handle MFA/CAPTCHA if needed |
| SQLite + Peewee | Zero-infrastructure persistent storage, simple ORM |

---

## 3. Project Structure

```
jb-search/
├── src/
│   └── jb_search/
│       ├── __init__.py
│       ├── main.py                   # Entry point — launches uvicorn
│       ├── models.py                 # Pydantic data models
│       ├── api/
│       │   ├── __init__.py
│       │   └── server.py             # FastAPI app + all routes
│       ├── parsers/
│       │   ├── __init__.py
│       │   └── resume_parser.py      # PDF/DOCX text extraction + LLM analysis
│       ├── scrapers/
│       │   ├── __init__.py
│       │   ├── linkedin_scraper.py   # LinkedIn job search
│       │   └── naukri_scraper.py     # Naukri job search (Playwright + BS4)
│       ├── tracker/
│       │   ├── __init__.py
│       │   └── db.py                 # SQLite applied-jobs store (Peewee)
│       ├── agents/
│       │   ├── __init__.py
│       │   └── workday_agent.py      # Playwright Workday automation agent
│       └── utils/
│           ├── __init__.py
│           ├── llm.py                # Ollama client (chat + embeddings)
│           └── matcher.py            # Cosine similarity job ranking
├── frontend/
│   ├── src/
│   │   ├── App.tsx                   # Router root
│   │   ├── main.tsx                  # React DOM entry point
│   │   ├── index.css                 # Tailwind base
│   │   ├── api/
│   │   │   └── client.ts             # Axios API client + TypeScript types
│   │   ├── components/
│   │   │   └── Layout.tsx            # Sidebar layout with nav links
│   │   └── pages/
│   │       ├── ResumeJobs.tsx        # Resume upload + job search + apply
│   │       ├── WorkdayApply.tsx      # Workday form + agent log + review
│   │       └── Tracker.tsx           # Applied jobs table + stats
│   ├── package.json
│   ├── vite.config.ts
│   └── tailwind.config.js
├── tests/
│   └── test_models.py
├── pyproject.toml
├── .env.example
├── .gitignore
├── SPEC.md
└── README.md
```

---

## 4. Setup & Installation

### Prerequisites

| Tool | Version | Purpose |
|---|---|---|
| Python | 3.11+ | Backend runtime |
| Node.js | 18+ | Frontend build tool |
| [Ollama](https://ollama.com) | Latest | Local LLM runtime |
| Chromium | Via Playwright | Browser automation |

### Backend

```bash
# Clone
git clone https://github.com/SreenathKalarickal/jb-search.git
cd jb-search

# Virtual environment
python -m venv .venv
source .venv/bin/activate       # macOS/Linux
.venv\Scripts\activate          # Windows

# Install Python packages (includes dev extras)
pip install -e ".[dev]"

# Install Chromium for Playwright
playwright install chromium

# Environment file
cp .env.example .env
```

### Ollama models

Ollama must be running before starting the backend.

```bash
# Install Ollama (macOS/Linux)
curl -fsSL https://ollama.com/install.sh | sh

# Pull required models
ollama pull llama3.2          # LLM for resume analysis
ollama pull nomic-embed-text  # Embeddings for job matching
```

### Frontend

```bash
cd frontend
npm install
```

---

## 5. Configuration

All configuration is via the `.env` file in the project root.

| Variable | Default | Description |
|---|---|---|
| `OLLAMA_HOST` | `http://localhost:11434` | URL of the Ollama server |
| `OLLAMA_LLM_MODEL` | `llama3.2` | Model used for resume analysis |
| `OLLAMA_EMBED_MODEL` | `nomic-embed-text` | Model used for job-matching embeddings |
| `DB_PATH` | `jb_search.db` | Path to the SQLite database file |

**Example `.env`:**
```env
OLLAMA_HOST=http://localhost:11434
OLLAMA_LLM_MODEL=llama3.2
OLLAMA_EMBED_MODEL=nomic-embed-text
DB_PATH=jb_search.db
```

To use a different LLM (e.g., Mistral), pull it first then update `.env`:
```bash
ollama pull mistral
# In .env:
OLLAMA_LLM_MODEL=mistral
```

---

## 6. Running the Application

Open **two terminals** from the project root:

```bash
# Terminal 1 — FastAPI backend
jb-search
# Server starts at http://localhost:8000
# Interactive API docs at http://localhost:8000/docs

# Terminal 2 — React frontend
cd frontend
npm run dev
# UI available at http://localhost:5173
```

---

## 7. Backend — FastAPI

The backend is defined in [src/jb_search/api/server.py](src/jb_search/api/server.py).

### API Endpoints

#### `POST /api/resume/analyse`

Accepts a resume file upload, extracts text, calls the local LLM, and returns a structured profile.

**Request:** `multipart/form-data`

| Field | Type | Required | Description |
|---|---|---|---|
| `file` | File | Yes | Resume file — `.pdf` or `.docx` only |

**Response `200`:**
```json
{
  "profile": {
    "name": "Jane Doe",
    "email": "jane@example.com",
    "phone": "9999999999",
    "skills": ["Python", "FastAPI", "SQL"],
    "experience": [
      {
        "company": "Acme Corp",
        "role": "Backend Engineer",
        "start_date": "Jan 2021",
        "end_date": "Mar 2024",
        "responsibilities": ["Built REST APIs", "Managed PostgreSQL"]
      }
    ],
    "education": [
      {
        "institution": "IIT Bombay",
        "degree": "B.Tech",
        "field": "Computer Science",
        "year": 2020
      }
    ],
    "certifications": ["AWS Solutions Architect"],
    "target_roles": ["Backend Engineer", "Senior Software Engineer"],
    "experience_years": 3.2
  },
  "resume_path": "/tmp/tmpXXXXXX.pdf"
}
```

**Errors:**
- `400` — Unsupported file type
- `500` — LLM analysis failed

---

#### `POST /api/jobs/search`

Searches LinkedIn and/or Naukri using the analysed resume profile. Requires `/api/resume/analyse` to have been called first in the same session.

**Request body:**
```json
{
  "linkedin": true,
  "naukri": true
}
```

**Response `200`:**
```json
{
  "jobs": [
    {
      "title": "Senior Backend Engineer",
      "company": "Startup XYZ",
      "location": "Bangalore, India",
      "url": "https://linkedin.com/jobs/view/123456",
      "portal": "linkedin",
      "match_score": 87.3,
      "required_experience": "3-5 years",
      "description": "..."
    }
  ]
}
```

Jobs are returned sorted by `match_score` descending.

**Errors:**
- `400` — No resume in session

---

#### `POST /api/jobs/apply`

Logs a list of selected job URLs as applied in the tracker. Only accepts URLs that were returned by the most recent `/api/jobs/search` call.

**Request body:**
```json
{
  "job_urls": [
    "https://linkedin.com/jobs/view/123456",
    "https://www.naukri.com/job-listings-xyz"
  ]
}
```

**Response `200`:**
```json
{ "applied": 2 }
```

---

#### `POST /api/workday/apply`

Runs the Workday automation agent synchronously. The browser is launched visibly (non-headless) so the user can intervene for MFA or CAPTCHA.

**Request body:**
```json
{
  "job_url": "https://company.wd5.myworkdayjobs.com/en-US/careers/job/...",
  "username": "user@example.com",
  "password": "mypassword"
}
```

**Response `200`:**
```json
{
  "success": true,
  "log": [
    { "step": "CHECKING_ACCOUNT", "message": "Checking if account exists for user@example.com..." },
    { "step": "LOGGING_IN",       "message": "Account found — logging in..." },
    { "step": "FILLING_FORM",     "message": "Filling application form..." },
    { "step": "DONE",             "message": "Application submitted successfully." }
  ],
  "filled_fields": {
    "First Name": "Jane",
    "Last Name": "Doe",
    "Email": "jane@example.com",
    "Phone": "9999999999",
    "Resume": "/tmp/tmpXXXXXX.pdf"
  },
  "needs_review": true
}
```

**Errors:**
- `400` — No resume in session

---

#### `GET /api/tracker`

Returns all applied jobs sorted by date descending.

**Response `200`:**
```json
[
  {
    "company": "Startup XYZ",
    "role": "Senior Backend Engineer",
    "portal": "linkedin",
    "applied_date": "2026-04-20 14:35",
    "status": "applied",
    "job_url": "https://linkedin.com/jobs/view/123456"
  }
]
```

---

### Request & Response Schemas

All schemas are Pydantic models defined inline in `server.py` or imported from `models.py`.

| Schema | Used by |
|---|---|
| `ResumeResponse` | `POST /api/resume/analyse` response |
| `SearchRequest` | `POST /api/jobs/search` request |
| `JobsResponse` | `POST /api/jobs/search` response |
| `ApplyRequest` | `POST /api/jobs/apply` request |
| `WorkdayRequest` | `POST /api/workday/apply` request |
| `WorkdayRunResponse` | `POST /api/workday/apply` response |
| `AppliedJobOut` | `GET /api/tracker` response |

---

### Session State

The server maintains a single in-memory dict `_session` for the current process. It stores:

| Key | Type | Set by |
|---|---|---|
| `profile` | `ResumeProfile` | `/api/resume/analyse` |
| `resume_path` | `str` | `/api/resume/analyse` |
| `jobs` | `list[JobListing]` | `/api/jobs/search` |
| `wd_filled` | `dict` | `/api/workday/apply` |

> **Note:** Session state resets on server restart. This is intentional for a single-user local tool.

---

## 8. Frontend — React

### Pages

#### Resume & Jobs (`/`)

File: [frontend/src/pages/ResumeJobs.tsx](frontend/src/pages/ResumeJobs.tsx)

**State managed:**

| State | Type | Description |
|---|---|---|
| `file` | `File \| null` | Uploaded resume file |
| `profile` | `ResumeProfile \| null` | Parsed profile from API |
| `jobs` | `JobListing[]` | Ranked job results |
| `selected` | `Set<string>` | Set of selected job URLs |
| `analysing` | `boolean` | Loading flag for resume analysis |
| `searching` | `boolean` | Loading flag for job search |
| `applying` | `boolean` | Loading flag for apply action |

**User flow:**
1. Drag-and-drop or click to upload resume → `analyseResume()` API call
2. Parsed profile shown in collapsible panel
3. Portal checkboxes + Search button → `searchJobs()` API call
4. Job cards rendered with match score badge and checkbox
5. Selected jobs counter + Apply button → `applyJobs()` API call

---

#### Workday Apply (`/workday`)

File: [frontend/src/pages/WorkdayApply.tsx](frontend/src/pages/WorkdayApply.tsx)

**State managed:**

| State | Type | Description |
|---|---|---|
| `jobUrl` | `string` | Workday job URL input |
| `email` | `string` | Username/email input |
| `password` | `string` | Password input |
| `running` | `boolean` | Agent is executing |
| `log` | `WorkdayStatusEvent[]` | Live agent progress steps |
| `filled` | `Record<string, string>` | Fields auto-filled by agent |
| `showReview` | `boolean` | Whether to show review panel |
| `done` | `boolean` | Application submitted |

**Agent step icons:** Each `WorkdayStep` enum value maps to a Lucide icon with a colour:

| Step | Icon | Colour |
|---|---|---|
| `CHECKING_ACCOUNT` | AlertCircle | Yellow |
| `LOGGING_IN` | AlertCircle | Blue |
| `CREATING_ACCOUNT` | AlertCircle | Purple |
| `FILLING_FORM` | AlertCircle | Blue |
| `DONE` | CheckCircle | Green |
| `FAILED` | XCircle | Red |

---

#### Applied Jobs (`/tracker`)

File: [frontend/src/pages/Tracker.tsx](frontend/src/pages/Tracker.tsx)

Fetches all applied jobs on mount via `getTracker()`. Displays:
- Three metric cards: Total Applied, Portals Used, Applied This Month
- Full data table with colour-coded `portal` and `status` badges
- External link icon per row linking to the original job posting
- Refresh button to re-fetch

---

### API Client

File: [frontend/src/api/client.ts](frontend/src/api/client.ts)

All HTTP calls go through an Axios instance pointed at `http://localhost:8000`.

| Function | Method | Endpoint |
|---|---|---|
| `analyseResume(file)` | POST | `/api/resume/analyse` |
| `searchJobs(linkedin, naukri)` | POST | `/api/jobs/search` |
| `applyJobs(job_urls)` | POST | `/api/jobs/apply` |
| `applyWorkday(url, username, password)` | POST | `/api/workday/apply` |
| `getTracker()` | GET | `/api/tracker` |

TypeScript interfaces (`ResumeProfile`, `JobListing`, `AppliedJob`, `WorkdayStatusEvent`) mirror the Pydantic models on the backend.

---

### Component Tree

```
App (BrowserRouter)
└── Layout (sidebar + <Outlet>)
    ├── / → ResumeJobs
    │       ├── Upload area (drag-and-drop)
    │       ├── Profile expander
    │       ├── Portal checkboxes
    │       ├── Job cards (map over jobs[])
    │       │   └── Checkbox + match badge + external link
    │       └── Apply button
    ├── /workday → WorkdayApply
    │       ├── URL / email / password form
    │       ├── Agent log (map over log[])
    │       └── Review panel (filled fields + Approve/Cancel)
    └── /tracker → Tracker
            ├── Stats cards (3×)
            └── Applied jobs table
```

---

## 9. Modules

### `models.py`

Pydantic v2 models shared across backend and agents.

| Class | Purpose |
|---|---|
| `WorkExperience` | A single work history entry |
| `Education` | A single education entry |
| `ResumeProfile` | Full parsed resume — returned by LLM |
| `JobListing` | A single job from any portal |
| `AppliedJob` | A record of a submitted application |
| `WorkdayCredentials` | Credentials for a Workday portal — `password` is `SecretStr` (never logged) |

---

### `parsers/resume_parser.py`

| Function | Description |
|---|---|
| `extract_text(path)` | Dispatches to PDF or DOCX extractor based on file extension |
| `_extract_text_pdf(path)` | Uses `pdfplumber` to extract all page text |
| `_extract_text_docx(path)` | Uses `python-docx` to join non-empty paragraph text |
| `analyse_resume(path)` | Extracts text → sends to LLM → parses JSON → returns `ResumeProfile` |

The LLM prompt instructs the model to return **pure JSON only** matching the `ResumeProfile` schema. The `target_roles` and `experience_years` fields are derived by the LLM from context, not directly extracted.

---

### `utils/llm.py`

Thin wrapper around the `ollama` Python SDK.

| Function | Description |
|---|---|
| `ask_llm(prompt)` | Sends a chat message to the configured LLM model, returns text response |
| `embed(text)` | Generates a float vector embedding for the given text |

Configuration is loaded from environment variables at import time. The Ollama client is a module-level singleton.

---

### `utils/matcher.py`

| Function | Description |
|---|---|
| `_cosine(a, b)` | Computes cosine similarity between two float vectors |
| `_profile_text(profile)` | Serialises a `ResumeProfile` to a plain text string for embedding |
| `score_and_rank(jobs, profile)` | Embeds the profile and each job, computes cosine similarity, sets `match_score`, returns jobs sorted descending |

Match score is expressed as a percentage (0–100). A score above ~70 indicates strong semantic alignment.

---

### `scrapers/linkedin_scraper.py`

Uses the `linkedin-jobs-scraper` library (Selenium-based, headless Chromium).

| Function | Description |
|---|---|
| `scrape_linkedin(profile, limit=30)` | Creates one `Query` per target role, runs the scraper, collects `JobListing` objects |

Errors from individual listings are silently skipped via the `Events.ERROR` handler to avoid aborting the full search.

---

### `scrapers/naukri_scraper.py`

Uses Playwright (async) with BeautifulSoup for HTML parsing.

| Function | Description |
|---|---|
| `_scrape_page(query, page_num)` | Opens Naukri search URL in headless Chromium, parses `article.jobTuple` cards |
| `scrape_naukri(profile, limit=30)` | Iterates over target roles, calls `_scrape_page`, builds `JobListing` objects |

A `User-Agent` header is set to avoid bot detection. `asyncio.run()` is used to call the async scraper from synchronous context.

---

### `tracker/db.py`

SQLite persistence via Peewee ORM. The database file path is read from `DB_PATH` env var (default: `jb_search.db`).

| Function | Description |
|---|---|
| `init_db()` | Opens connection and creates `applied_jobs` table if not exists |
| `save_applied_job(...)` | Inserts a new record using `get_or_create` — duplicate URLs are silently ignored |
| `get_all_applied()` | Returns all records ordered by `applied_date` descending |
| `update_status(job_url, status)` | Updates the status of a specific record by URL |

**`AppliedJobRecord` columns:**

| Column | Type | Notes |
|---|---|---|
| `company` | CharField | |
| `role` | CharField | |
| `applied_date` | DateTimeField | Default: `datetime.now` |
| `portal` | CharField | `naukri`, `linkedin`, or `workday` |
| `job_url` | CharField | `unique=True` — prevents duplicate entries |
| `status` | CharField | Default: `applied` |

---

### `agents/workday_agent.py`

The most complex module. Runs a Playwright browser in **non-headless mode** so the user can see what is happening and intervene for MFA.

#### `WorkdayStep` enum

```
CHECKING_ACCOUNT → LOGGING_IN ──────────┐
                └→ CREATING_ACCOUNT ────┤
                                        ↓
                               FILLING_FORM
                                        ↓
                             AWAITING_APPROVAL
                                        ↓
                   approved? → SUBMITTING → DONE
                   cancelled? → FAILED
```

#### Internal functions

| Function | Description |
|---|---|
| `_account_exists(page, email)` | Enters email, clicks Next/Continue, checks page for "no account found" signals; returns `True` if password field appears |
| `_login(page, email, password)` | Fills password field, clicks Sign In, checks for error messages |
| `_create_account(page, creds, profile)` | Clicks Create Account, fills registration form from profile + credentials |
| `_fill_application(page, profile, resume_path)` | Fills personal fields; uploads resume file (handles both visible and hidden file inputs); returns dict of filled fields |
| `_run_workday(...)` | Async orchestrator — combines all steps, calls `on_progress` and `on_review` callbacks |
| `apply_workday(...)` | Public sync wrapper — calls `asyncio.run(_run_workday(...))` |

#### Callbacks

The `apply_workday` function accepts two callbacks:

- `on_progress(WorkdayProgress)` — called at each step transition; used by the API to build the log
- `on_review(dict) -> bool` — called with filled fields before submitting; must return `True` to proceed or `False` to cancel

---

## 10. Data Models

### `ResumeProfile`

```python
class ResumeProfile(BaseModel):
    name: str
    email: str
    phone: str = ""
    skills: list[str] = []
    experience: list[WorkExperience] = []
    education: list[Education] = []
    certifications: list[str] = []
    target_roles: list[str] = []    # LLM-derived
    experience_years: float = 0.0   # LLM-derived
```

### `WorkExperience`

```python
class WorkExperience(BaseModel):
    company: str
    role: str
    start_date: str
    end_date: str | None = None
    responsibilities: list[str] = []
```

### `Education`

```python
class Education(BaseModel):
    institution: str
    degree: str
    field: str
    year: int | None = None
```

### `JobListing`

```python
class JobListing(BaseModel):
    title: str
    company: str
    location: str
    url: str
    portal: Literal["naukri", "linkedin", "workday"]
    match_score: float = 0.0
    required_experience: str = ""
    description: str = ""
```

### `AppliedJob`

```python
class AppliedJob(BaseModel):
    company: str
    role: str
    applied_date: datetime
    portal: str
    job_url: str
    status: Literal["applied", "failed", "pending"] = "applied"
```

### `WorkdayCredentials`

```python
class WorkdayCredentials(BaseModel):
    job_url: str
    username: str
    password: SecretStr    # never serialised as plain text
    is_new_account: bool = False
```

---

## 11. User Flows

### Flow A — LinkedIn / Naukri Auto-Apply

```
User uploads resume (PDF/DOCX)
    │
    ▼ POST /api/resume/analyse
    │
    ├─ pdfplumber / python-docx → raw text
    ├─ Ollama LLM → structured JSON
    └─ ResumeProfile returned to frontend
    │
    ▼ User selects portals, clicks "Search Jobs"
    │
    ▼ POST /api/jobs/search
    │
    ├─ linkedin-jobs-scraper → JobListing[]
    ├─ Playwright + BS4 (Naukri) → JobListing[]
    ├─ nomic-embed-text cosine similarity → match scores
    └─ Ranked JobListing[] returned
    │
    ▼ User checks jobs, clicks "Apply to Selected"
    │
    ▼ POST /api/jobs/apply
    │
    └─ save_applied_job() → SQLite DB
```

### Flow B — Workday Single-Job Apply

```
User enters: URL + email + password → "Start Application"
    │
    ▼ POST /api/workday/apply
    │
    ├─ Playwright opens Workday job URL
    ├─ Clicks "Apply Now"
    ├─ Enters email on sign-in page
    │
    ├─ Account exists?
    │   ├─ YES → _login() with password
    │   └─ NO  → _create_account() with resume data + password
    │
    ├─ _fill_application() — fills fields + uploads resume
    ├─ on_review(filled_fields) called → returned to frontend
    │
    ▼ Frontend shows review panel
    │
    ├─ User clicks "Approve & Submit"
    │   └─ Agent clicks Submit button → save_applied_job()
    │
    └─ User clicks "Cancel"
        └─ Agent exits without submitting
```

---

## 12. Security

| Concern | Mitigation |
|---|---|
| Credential storage | Passwords are never written to disk; `SecretStr` prevents accidental logging or serialisation |
| LLM data privacy | All inference runs locally via Ollama — resume text never leaves the machine |
| Resume file handling | Stored in OS temp directory (`tempfile.NamedTemporaryFile`); not persisted long-term |
| CORS | FastAPI CORS middleware restricts origins to `localhost:5173` and `localhost:3000` |
| SQL injection | Peewee ORM uses parameterised queries |
| `.env` secrets | `.gitignore` excludes `.env` from version control |

---

## 13. Tech Stack

| Layer | Library | License | Version |
|---|---|---|---|
| Backend API | `fastapi` | MIT | ≥0.111 |
| ASGI server | `uvicorn` | BSD | ≥0.30 |
| File upload | `python-multipart` | Apache 2.0 | ≥0.0.9 |
| Resume PDF | `pdfplumber` | MIT | ≥0.11 |
| Resume DOCX | `python-docx` | MIT | ≥1.1 |
| Local LLM | `ollama` | MIT | ≥0.2 |
| LLM model | Llama 3.2 (Meta) | Llama 3.2 Community | — |
| Embeddings model | nomic-embed-text | Apache 2.0 | — |
| Data validation | `pydantic` | MIT | ≥2.7 |
| Browser automation | `playwright` | Apache 2.0 | ≥1.44 |
| HTTP client | `httpx` | BSD | ≥0.27 |
| HTML parsing | `beautifulsoup4` + `lxml` | MIT / BSD | ≥4.12 |
| LinkedIn scraper | `linkedin-jobs-scraper` | MIT | ≥2.5 |
| ORM / DB | `peewee` + SQLite | MIT | ≥3.17 |
| Config | `python-dotenv` | BSD | ≥1.0 |
| Frontend | React + TypeScript | MIT | 18+ |
| Build tool | Vite | MIT | ≥5 |
| Styling | Tailwind CSS | MIT | 3 |
| Routing | `react-router-dom` | MIT | ≥6 |
| HTTP (frontend) | `axios` | MIT | ≥1 |
| Icons | `lucide-react` | ISC | ≥0.3 |

---

## 14. Testing

Tests live in `tests/`. Run with:

```bash
pytest
```

### `tests/test_models.py`

| Test | Asserts |
|---|---|
| `test_resume_profile_defaults` | `skills` defaults to `[]`, `experience_years` to `0.0` |
| `test_job_listing_portal_literal` | Portal field accepts valid literal `"linkedin"` |
| `test_applied_job_default_status` | `status` defaults to `"applied"` |
| `test_workday_credentials_secret` | `SecretStr` hides password in `str()` representation |

### Adding tests

For scraper tests, use `pytest-playwright` fixtures:

```python
# tests/test_naukri.py
import pytest
from jb_search.scrapers.naukri_scraper import _scrape_page

@pytest.mark.asyncio
async def test_scrape_page_returns_list():
    results = await _scrape_page("python-developer", 1)
    assert isinstance(results, list)
```

For API tests, use `httpx.AsyncClient` with the FastAPI `app`:

```python
# tests/test_api.py
import pytest
from httpx import AsyncClient
from jb_search.api.server import app

@pytest.mark.asyncio
async def test_tracker_empty():
    async with AsyncClient(app=app, base_url="http://test") as client:
        r = await client.get("/api/tracker")
    assert r.status_code == 200
    assert isinstance(r.json(), list)
```

---

## 15. Troubleshooting

### Ollama not responding

```
ConnectionRefusedError: [Errno 111] Connection refused
```

Ensure Ollama is running:
```bash
ollama serve
```

### Model not found

```
ollama._types.ResponseError: model 'llama3.2' not found
```

Pull the model:
```bash
ollama pull llama3.2
ollama pull nomic-embed-text
```

### LLM returns non-JSON

The resume parser expects pure JSON from the LLM. If the model returns markdown or explanatory text:
- Try a different model: set `OLLAMA_LLM_MODEL=mistral` in `.env`
- Mistral is generally more reliable at following strict JSON-only instructions

### Playwright browser not found

```
playwright._impl._errors.Error: Executable doesn't exist
```

Install Chromium:
```bash
playwright install chromium
```

### CORS errors in browser

Ensure the frontend is running on port `5173` or `3000`. If using a different port, add it to the `allow_origins` list in [src/jb_search/api/server.py](src/jb_search/api/server.py):

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:YOUR_PORT"],
    ...
)
```

### Naukri scraper returns empty results

Naukri periodically changes its HTML structure. If `article.jobTuple` selector stops matching:
1. Open `https://www.naukri.com/python-developer-jobs` in a browser
2. Inspect the job card element
3. Update the selector in [src/jb_search/scrapers/naukri_scraper.py](src/jb_search/scrapers/naukri_scraper.py)

### Workday — login loop / MFA

The Workday agent runs with `headless=False` intentionally. If MFA is required, the browser window will be visible — complete the MFA manually in the browser window while the agent waits.

### SQLite locked

If you see `OperationalError: database is locked`, another process has the DB open. Close all other terminals running the backend, or change `DB_PATH` in `.env` to a different file path.
