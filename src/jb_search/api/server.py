from __future__ import annotations

import asyncio
import logging
import tempfile
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from jb_search.parsers.resume_parser import analyse_resume
from jb_search.scrapers.linkedin_scraper import scrape_linkedin
from jb_search.scrapers.naukri_scraper import scrape_naukri
from jb_search.utils.matcher import score_and_rank
from jb_search.tracker.db import get_all_applied, save_applied_job
from jb_search.agents.workday_agent import apply_workday, WorkdayProgress, WorkdayStep
from jb_search.models import ResumeProfile, JobListing, WorkdayCredentials

logger = logging.getLogger(__name__)

app = FastAPI(title="jb-search API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory session store (single-user app)
_session: dict = {}


# ---------------------------------------------------------------------------
# Resume
# ---------------------------------------------------------------------------

class ResumeResponse(BaseModel):
    profile: ResumeProfile
    resume_path: str


@app.post("/api/resume/analyse", response_model=ResumeResponse)
async def analyse(file: UploadFile = File(...)):
    suffix = Path(file.filename or "resume").suffix.lower()
    if suffix not in (".pdf", ".docx"):
        raise HTTPException(400, "Only PDF and DOCX files are supported.")

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name

    try:
        profile = analyse_resume(Path(tmp_path))
    except Exception as e:
        raise HTTPException(500, f"Resume analysis failed: {e}")

    _session["profile"] = profile
    _session["resume_path"] = tmp_path
    return ResumeResponse(profile=profile, resume_path=tmp_path)


# ---------------------------------------------------------------------------
# Jobs
# ---------------------------------------------------------------------------

class SearchRequest(BaseModel):
    linkedin: bool = True
    naukri: bool = True


class JobsResponse(BaseModel):
    jobs: list[JobListing]


@app.post("/api/jobs/search", response_model=JobsResponse)
def search_jobs(req: SearchRequest):
    profile: ResumeProfile | None = _session.get("profile")
    if not profile:
        raise HTTPException(400, "No resume analysed yet. Upload a resume first.")

    jobs: list[JobListing] = []
    portal_results = {}
    
    # Note: LinkedIn scraper is currently disabled due to library incompatibility with LinkedIn's DOM
    if req.linkedin:
        logger.warning("LinkedIn scraping is temporarily disabled (library incompatibility)")
        portal_results["linkedin"] = -1  # -1 indicates disabled
    
    if req.naukri:
        try:
            naukri_jobs = scrape_naukri(profile)
            portal_results["naukri"] = len(naukri_jobs)
            jobs += naukri_jobs
            if naukri_jobs:
                logger.info(f"Successfully scraped {len(naukri_jobs)} jobs from Naukri")
            else:
                logger.warning("Naukri returned no results (may be experiencing issues)")
        except Exception as e:
            portal_results["naukri"] = 0
            logger.error(f"Naukri scraping failed: {e}", exc_info=True)

    if not jobs:
        msg = "Job scraping returned no results. "
        if portal_results.get("linkedin") == -1:
            msg += "LinkedIn is temporarily disabled. "
        msg += "Please try: 1) Refine your target roles, 2) Use specific skill keywords, 3) Try again later"
        raise HTTPException(503, msg)

    ranked = score_and_rank(jobs, profile)
    _session["jobs"] = ranked
    logger.info(f"Total jobs ranked: {len(ranked)} from {portal_results}")
    return JobsResponse(jobs=ranked)


class ApplyRequest(BaseModel):
    job_urls: list[str]


@app.post("/api/jobs/apply")
def apply_jobs(req: ApplyRequest):
    jobs: list[JobListing] = _session.get("jobs", [])
    job_map = {j.url: j for j in jobs}
    applied = []

    for url in req.job_urls:
        job = job_map.get(url)
        if job:
            save_applied_job(
                company=job.company,
                role=job.title,
                portal=job.portal,
                job_url=job.url,
                status="applied",
            )
            applied.append(url)

    return {"applied": len(applied)}


# ---------------------------------------------------------------------------
# Workday
# ---------------------------------------------------------------------------

class WorkdayRequest(BaseModel):
    job_url: str
    username: str
    password: str


class WorkdayStatusEvent(BaseModel):
    step: str
    message: str


class WorkdayRunResponse(BaseModel):
    success: bool
    log: list[WorkdayStatusEvent]
    filled_fields: dict
    needs_review: bool


@app.post("/api/workday/apply", response_model=WorkdayRunResponse)
def workday_apply(req: WorkdayRequest):
    profile: ResumeProfile | None = _session.get("profile")
    if not profile:
        raise HTTPException(400, "No resume analysed yet.")

    creds = WorkdayCredentials(
        job_url=req.job_url,
        username=req.username,
        password=req.password,
    )
    log: list[WorkdayStatusEvent] = []
    filled: dict = {}
    # Collect filled fields but don't auto-submit — frontend sends confirmation
    review_event = asyncio.Event()
    _session["wd_approved"] = False

    def on_progress(p: WorkdayProgress):
        log.append(WorkdayStatusEvent(step=p.step.name, message=p.message))

    def on_review(f: dict) -> bool:
        filled.update(f)
        _session["wd_filled"] = f
        return True  # actual approval is a separate endpoint call

    success = apply_workday(
        creds,
        profile,
        _session.get("resume_path", ""),
        on_progress,
        on_review,
    )

    if success:
        save_applied_job(
            company="(Workday)",
            role="(Workday)",
            portal="workday",
            job_url=req.job_url,
            status="applied",
        )

    return WorkdayRunResponse(
        success=success,
        log=log,
        filled_fields=filled,
        needs_review=bool(filled),
    )


# ---------------------------------------------------------------------------
# Tracker
# ---------------------------------------------------------------------------

class AppliedJobOut(BaseModel):
    company: str
    role: str
    portal: str
    applied_date: str
    status: str
    job_url: str


@app.get("/api/tracker", response_model=list[AppliedJobOut])
def get_tracker():
    return [
        AppliedJobOut(
            company=r.company,
            role=r.role,
            portal=r.portal,
            applied_date=r.applied_date.strftime("%Y-%m-%d %H:%M"),
            status=r.status,
            job_url=r.job_url,
        )
        for r in get_all_applied()
    ]
