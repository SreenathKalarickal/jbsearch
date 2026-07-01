# jb-search

An agentic Python tool that automatically finds and applies to jobs on **Naukri**, **LinkedIn**, and **Workday** portals based on your resume.

The UI is a **React + Tailwind** web app backed by a **FastAPI** server.

---

## Features

- Upload your resume as **PDF or DOCX**
- LLM analyses your resume via **Groq** (free cloud API — no local GPU needed)
- Searches Naukri & LinkedIn and ranks matches by relevance
- **Checkbox UI** to select which jobs to apply to
- Tracks all applied jobs (company, role, date, portal, status)
- **Workday automation** — detects existing account or creates one, fills the form, lets you review before submitting

---

## Requirements

- Python 3.9+
- Node.js 18+
- A free [Groq API key](https://console.groq.com) (no credit card required)

---

## Installation

### Backend

```bash
# 1. Clone the repo
git clone https://github.com/SreenathKalarickal/jb-search.git
cd jb-search

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # macOS / Linux
.venv\Scripts\activate           # Windows

# 3. Install Python dependencies
pip install --upgrade pip hatchling
pip install -e ".[dev]"

# 4. Install Playwright browser (needed for Naukri scraping and Workday automation)
playwright install chromium

# 5. Copy and configure environment
cp .env.example .env
# Then edit .env and set your GROQ_API_KEY
```

### Frontend

```bash
cd frontend
npm install
```

---

## Configuration

Edit `.env`:

```env
# LLM provider: "groq" (default) or "ollama" (local)
LLM_PROVIDER=groq

# Get a free key at https://console.groq.com
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile

# Only needed if LLM_PROVIDER=ollama
OLLAMA_HOST=http://localhost:11434
OLLAMA_LLM_MODEL=llama3.2
OLLAMA_EMBED_MODEL=nomic-embed-text

# Storage
DB_PATH=jb_search.db
```

### Getting a Groq API key

1. Go to [console.groq.com](https://console.groq.com) and sign in
2. Navigate to **API Keys → Create new key**
3. Copy the key and paste it into `.env` as `GROQ_API_KEY`

No credit card or local GPU required.

---

## Running the app

Open **two terminals**:

```bash
# Terminal 1 — FastAPI backend (http://localhost:8000)
jb-search

# Terminal 2 — React frontend (http://localhost:5173)
cd frontend && npm run dev
```

Then open `http://localhost:5173` in your browser.

---

## Usage

### Page 1 — Resume & Jobs

1. Click the upload area and choose your resume (PDF or DOCX)
2. Click **Analyse Resume** — the LLM parses skills, experience, and target roles
3. Select which portals to search (LinkedIn, Naukri, or both)
4. Click **Search Jobs** — results are ranked by match score
5. Check the jobs you want to apply to
6. Click **Apply to Selected Jobs** — applications are logged to the tracker

### Page 2 — Workday Apply

1. Paste the **Workday job URL**
2. Enter your **email / username** and **password**
3. Click **Start Application**

The agent will:
- Check whether an account exists for that email
  - **Account found** → logs in automatically
  - **No account** → creates a new account using your resume details
- Fill the application form from your resume
- Show a **review panel** listing every filled field
- Submit only after you click **Approve & Submit**

### Page 3 — Applied Jobs

- Table of all applications (company, role, portal, date, status)
- Summary stats: total applied, portals used, applied this month
- Click the external link icon to open the original job posting

---

## Using Ollama instead of Groq (optional)

If you prefer fully local inference, install Ollama and switch the provider:

```bash
# macOS
brew install ollama

# Pull required models
ollama pull llama3.2
ollama pull nomic-embed-text
```

Update `.env`:

```env
LLM_PROVIDER=ollama
```

Note: Llama 3.2 requires ~4 GB RAM. Use `llama3.2:1b` (~700 MB) on low-resource machines.

---

## API Reference

| Method | Endpoint              | Description                         |
|--------|-----------------------|-------------------------------------|
| POST   | `/api/resume/analyse` | Upload and analyse a resume file    |
| POST   | `/api/jobs/search`    | Search LinkedIn / Naukri            |
| POST   | `/api/jobs/apply`     | Log selected jobs as applied        |
| POST   | `/api/workday/apply`  | Run the Workday automation agent    |
| GET    | `/api/tracker`        | Fetch all applied jobs              |

Interactive docs available at `http://localhost:8000/docs`.

---

## Running Tests

```bash
pytest
```

---

## Tech Stack

| Component          | Library                              |
|--------------------|--------------------------------------|
| Backend API        | `fastapi` + `uvicorn`                |
| Frontend           | React + Vite + Tailwind CSS          |
| Resume parsing     | `pdfplumber`, `python-docx`          |
| LLM (cloud)        | `groq` + Llama 3.3 70B (default)     |
| LLM (local)        | `ollama` + Llama 3.2 (optional)      |
| Job matching       | `nomic-embed-text` embeddings        |
| Browser automation | `playwright`                         |
| Storage            | SQLite via `peewee`                  |
| Validation         | `pydantic`                           |

---

## License

GNU General Public License v3 — see [LICENSE](LICENSE).
