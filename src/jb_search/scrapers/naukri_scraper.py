from __future__ import annotations

import asyncio
import logging

from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

from jb_search.models import JobListing, ResumeProfile

logger = logging.getLogger(__name__)

_BASE_URL = "https://www.naukri.com/{query}-jobs"


async def _scrape_page(query: str, page_num: int) -> list[dict]:
    """Scrape a single Naukri search results page."""
    url = f"https://www.naukri.com/{query}-jobs-{page_num}" if page_num > 1 else f"https://www.naukri.com/{query}-jobs"
    jobs = []

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36"
            )
            await page.goto(url, wait_until="networkidle", timeout=60000)
            await page.wait_for_timeout(3000)
            html = await page.content()
            await browser.close()

        logger.debug(f"Naukri: Got {len(html)} bytes of HTML for {url}")
        
        soup = BeautifulSoup(html, "lxml")
        
        # Try multiple selector variations
        cards = soup.select("article.jobTuple")
        logger.debug(f"Naukri: Found {len(cards)} cards with 'article.jobTuple'")
        
        if not cards:
            # Fallback selector patterns
            cards = soup.select("article[data-jobid]")
            logger.debug(f"Naukri: Fallback found {len(cards)} cards with 'article[data-jobid]'")
        
        if not cards:
            cards = soup.select("div.jobTuple")
            logger.debug(f"Naukri: Fallback found {len(cards)} cards with 'div.jobTuple'")
        
        for card in cards:
            try:
                title_el = card.select_one("a.title") or card.select_one("a[href*='job']")
                company_el = card.select_one("a.subTitle") or card.select_one("a.companyName")
                location_el = card.select_one("li.location span") or card.select_one("span.location")
                exp_el = card.select_one("li.experience span") or card.select_one("span.experience")
                link = title_el["href"] if title_el and title_el.get("href") else ""
                
                # Only add job if we have at least a title and URL
                if title_el and link:
                    jobs.append({
                        "title": title_el.get_text(strip=True),
                        "company": company_el.get_text(strip=True) if company_el else "",
                        "location": location_el.get_text(strip=True) if location_el else "",
                        "required_experience": exp_el.get_text(strip=True) if exp_el else "",
                        "url": link,
                    })
            except Exception as e:
                logger.debug(f"Naukri: Failed to parse job card: {e}")
                continue
                
    except Exception as e:
        logger.error(f"Naukri: Failed to scrape page {url}: {type(e).__name__}: {e}")
    
    return jobs


def scrape_naukri(profile: ResumeProfile, limit: int = 30) -> list[JobListing]:
    """Scrape Naukri jobs with error handling."""
    results: list[JobListing] = []
    
    # Use target_roles if available, otherwise fall back to skills
    search_terms = profile.target_roles if profile.target_roles else profile.skills[:3]
    
    if not search_terms:
        logger.warning("Naukri: No target roles or skills provided")
        return results
    
    per_search = max(1, limit // max(len(search_terms), 1))
    logger.info(f"Naukri: Scraping {len(search_terms)} terms, {per_search} jobs per term")
    
    for term in search_terms:
        try:
            query_slug = term.lower().replace(" ", "-")
            logger.debug(f"Naukri: Scraping term: {term}")
            raw = asyncio.run(_scrape_page(query_slug, 1))
            
            for item in raw[:per_search]:
                if item["url"]:
                    results.append(
                        JobListing(
                            title=item["title"],
                            company=item["company"],
                            location=item["location"],
                            url=item["url"],
                            portal="naukri",
                            required_experience=item["required_experience"],
                        )
                    )
            logger.debug(f"Naukri: Got {len(raw)} results for term '{term}'")
        except Exception as e:
            logger.error(f"Naukri: Failed to scrape term '{term}': {type(e).__name__}: {e}")
            continue
    
    logger.info(f"Naukri: Successfully scraped {len(results)} total jobs")
    return results
