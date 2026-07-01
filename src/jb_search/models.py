from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, SecretStr


class WorkExperience(BaseModel):
    company: str
    role: str
    start_date: str
    end_date: str | None = None
    responsibilities: list[str] = []


class Education(BaseModel):
    institution: str
    degree: str
    field: str | None = None
    year: int | None = None


class ResumeProfile(BaseModel):
    name: str
    email: str
    phone: str = ""
    skills: list[str] = []
    experience: list[WorkExperience] = []
    education: list[Education] = []
    certifications: list[str] = []
    target_roles: list[str] = []   # derived by LLM
    experience_years: float = 0.0  # derived


class JobListing(BaseModel):
    title: str
    company: str
    location: str
    url: str
    portal: Literal["naukri", "linkedin", "workday"]
    match_score: float = 0.0
    required_experience: str = ""
    description: str = ""


class AppliedJob(BaseModel):
    company: str
    role: str
    applied_date: datetime = datetime.now()
    portal: str
    job_url: str
    status: Literal["applied", "failed", "pending"] = "applied"


class WorkdayCredentials(BaseModel):
    job_url: str
    username: str
    password: SecretStr
    is_new_account: bool = False
