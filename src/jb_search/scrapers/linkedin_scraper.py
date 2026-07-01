from __future__ import annotations

import logging

from jb_search.models import JobListing, ResumeProfile

logger = logging.getLogger(__name__)


def scrape_linkedin(profile: ResumeProfile, limit: int = 30) -> list[JobListing]:
    """LinkedIn scraper is currently disabled.
    
    The linkedin-jobs-scraper library is incompatible with LinkedIn's current DOM structure.
    Selenium JavaScript injection fails with: 'Cannot read properties of undefined (reading querySelector)'
    
    TODO: Consider alternatives:
    - Playwright-based custom scraper
    - Alternative library: linkedin-api (but has auth issues)
    - Use LLM to generate job descriptions based on title + company
    
    Returns empty list.
    """
    logger.warning(
        "LinkedIn scraping is disabled due to library incompatibility. "
        "This library's JavaScript selectors no longer work with LinkedIn's current DOM. "
        "Please use Naukri for job searches or manually add LinkedIn jobs."
    )
    return []
