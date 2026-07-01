---
name: jb-search project context
description: Goals, scope, and tech decisions for the jb-search agentic job application tool
type: project
---

Python agentic app to automate job applications on Naukri, LinkedIn, and Workday portals.

**Core flows:**
1. Upload resume (PDF/DOCX) → LLM analysis → job search on Naukri/LinkedIn → checkbox approval → auto-apply → track in Applied Jobs
2. Workday: user provides job URL + credentials → agent fills form → user reviews → submits

**Key tech decisions:**
- Claude API for resume analysis and job matching
- Playwright for browser automation (Naukri, LinkedIn scraping, Workday form filling)
- SQLite or TinyDB for applied jobs tracking
- `textual` or `rich`+`questionary` for TUI/checkbox UI
- Credentials never persisted to disk (memory-only)

**Why:** Fully agentic, user retains approval control before any application is submitted.
**How to apply:** When implementing features, refer to SPEC.md for data models, flows, and scope boundaries.
