#!/usr/bin/env python3
"""Quick diagnostic script to test scrapers independently."""

import logging
from jb_search.models import ResumeProfile
from jb_search.scrapers.naukri_scraper import scrape_naukri

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Create a minimal test profile
test_profile = ResumeProfile(
    name="Test User",
    email="test@example.com",
    phone="1234567890",
    target_roles=["Python Developer", "Software Engineer"],  # Add test roles
    skills=["Python", "JavaScript", "Docker"],
)

print("=" * 60)
print("Testing Naukri Scraper")
print("=" * 60)
print(f"Profile target_roles: {test_profile.target_roles}")

try:
    results = scrape_naukri(test_profile, limit=10)
    print(f"\nNaukri Results: {len(results)} jobs found")
    for i, job in enumerate(results[:3], 1):
        print(f"\n{i}. {job.title}")
        print(f"   Company: {job.company}")
        print(f"   Location: {job.location}")
        print(f"   URL: {job.url}")
except Exception as e:
    print(f"\nNaukri FAILED: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("Done")
print("=" * 60)
