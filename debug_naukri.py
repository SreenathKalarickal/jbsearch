#!/usr/bin/env python3
"""Debug script to check Naukri page structure."""

import asyncio
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright


async def debug_naukri():
    """Fetch Naukri page and show available selectors."""
    url = "https://www.naukri.com/python-jobs"
    
    print(f"Fetching: {url}")
    print("=" * 80)
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        
        try:
            await page.goto(url, wait_until="networkidle", timeout=60000)
            print("✓ Page loaded successfully")
            
            await page.wait_for_timeout(3000)
            html = await page.content()
            print(f"✓ Got {len(html)} bytes of HTML")
            
            soup = BeautifulSoup(html, "lxml")
            
            # Test different selectors
            selectors = [
                "article.jobTuple",
                "article[data-jobid]",
                "div.jobTuple",
                "div.jobCard",
                "div[data-jobid]",
                "article",
                "div.job",
            ]
            
            print("\nSelector Results:")
            print("-" * 80)
            for selector in selectors:
                elements = soup.select(selector)
                print(f"{selector:30} → {len(elements):3} matches")
            
            # Find job title patterns
            print("\nSearching for job titles...")
            print("-" * 80)
            titles = soup.select("a.title")
            print(f"a.title → {len(titles)} matches")
            if titles:
                print("  First 3 titles:")
                for title in titles[:3]:
                    print(f"    - {title.get_text(strip=True)}")
            
            # Look for any links that might be jobs
            all_links = soup.find_all("a", limit=20)
            print(f"\nFirst 20 links on page:")
            for i, link in enumerate(all_links, 1):
                href = link.get("href", "")
                text = link.get_text(strip=True)[:50]
                print(f"  {i:2}. {text:50} → {href[:60]}")
                
        except Exception as e:
            print(f"✗ Error: {type(e).__name__}: {e}")
        finally:
            await browser.close()


if __name__ == "__main__":
    asyncio.run(debug_naukri())
