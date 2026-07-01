from __future__ import annotations

import math

from jb_search.models import JobListing, ResumeProfile
from jb_search.utils.llm import embed


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x ** 2 for x in a))
    norm_b = math.sqrt(sum(x ** 2 for x in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def _profile_text(profile: ResumeProfile) -> str:
    parts = [
        f"Skills: {', '.join(profile.skills)}",
        f"Target roles: {', '.join(profile.target_roles)}",
        f"Experience: {profile.experience_years} years",
    ]
    for exp in profile.experience:
        parts.append(f"{exp.role} at {exp.company}: {' '.join(exp.responsibilities)}")
    return "\n".join(parts)


def score_and_rank(
    jobs: list[JobListing],
    profile: ResumeProfile,
) -> list[JobListing]:
    if not jobs:
        return []

    profile_vec = embed(_profile_text(profile))

    for job in jobs:
        job_text = f"{job.title} {job.company} {job.description} {job.required_experience}"
        job_vec = embed(job_text)
        job.match_score = round(_cosine(profile_vec, job_vec) * 100, 1)

    return sorted(jobs, key=lambda j: j.match_score, reverse=True)
