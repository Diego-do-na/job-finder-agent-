import asyncio
import random
from urllib.parse import quote_plus
from playwright.async_api import async_playwright

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)

async def _delay():
    await asyncio.sleep(random.uniform(1.5, 3.5))


async def scrape_linkedin(keywords, location="Guadalajara"):
    results = []
    url = (
        f"https://www.linkedin.com/jobs/search/"
        f"?keywords={quote_plus(keywords)}"
        f"&location={quote_plus(location)}"
        f"&f_TPR=r2592000"
    )
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(user_agent=UA)
            page    = await context.new_page()

            await page.goto(url, timeout=20000)
            await _delay()

            # Detect login wall or authwall redirect
            if "authwall" in page.url or "/login" in page.url:
                await browser.close()
                return []

            content = await page.content()
            if " LinkedIn" in content and "Sign in" in content and "jobs-search__results-list" not in content:
                await browser.close()
                return []

            try:
                await page.wait_for_selector("ul.jobs-search__results-list", timeout=8000)
            except Exception:
                await browser.close()
                return []

            items = await page.query_selector_all("ul.jobs-search__results-list li")

            for item in items[:10]:
                try:
                    title_el   = await item.query_selector(".base-search-card__title")
                    company_el = await item.query_selector(".base-search-card__subtitle")
                    loc_el     = await item.query_selector(".job-search-card__location")
                    link_el    = await item.query_selector("a.base-card__full-link")

                    title   = (await title_el.inner_text()).strip()   if title_el   else ""
                    company = (await company_el.inner_text()).strip() if company_el else ""
                    loc     = (await loc_el.inner_text()).strip()     if loc_el     else ""
                    href    = await link_el.get_attribute("href")     if link_el    else ""

                    if title:
                        results.append({
                            "title":       title,
                            "company":     company,
                            "location":    loc,
                            "description": "",
                            "url":         href or "",
                            "salary":      "No especificado",
                            "source":      "LinkedIn"
                        })
                except Exception:
                    continue

            await browser.close()
    except Exception:
        pass

    return results


async def scrape_indeed(keywords, location="Guadalajara, Jalisco"):
    results = []
    url = (
        f"https://mx.indeed.com/jobs"
        f"?q={quote_plus(keywords)}"
        f"&l={quote_plus(location)}"
        f"&fromage=30"
    )
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(user_agent=UA)
            page    = await context.new_page()

            await page.goto(url, timeout=20000)
            await _delay()

            try:
                await page.wait_for_selector("#mosaic-provider-jobcards", timeout=8000)
            except Exception:
                await browser.close()
                return []

            cards = await page.query_selector_all("#mosaic-provider-jobcards li")

            for card in cards[:10]:
                try:
                    # Title — try several selectors Indeed uses
                    title_el = await card.query_selector('[data-testid="jobsearch-JobInfoHeader-title"] span')
                    if not title_el:
                        title_el = await card.query_selector(".jobTitle span")
                    if not title_el:
                        title_el = await card.query_selector("h2.jobTitle")

                    company_el = await card.query_selector('[data-testid="company-name"]')
                    loc_el     = await card.query_selector('[data-testid="text-location"]')
                    link_el    = await card.query_selector("a[id^='job_']")
                    if not link_el:
                        link_el = await card.query_selector("a.jcs-JobTitle")

                    title   = (await title_el.inner_text()).strip()   if title_el   else ""
                    company = (await company_el.inner_text()).strip() if company_el else ""
                    loc     = (await loc_el.inner_text()).strip()     if loc_el     else ""
                    href    = await link_el.get_attribute("href")     if link_el    else ""

                    if href and not href.startswith("http"):
                        href = "https://mx.indeed.com" + href

                    if title:
                        results.append({
                            "title":       title,
                            "company":     company,
                            "location":    loc,
                            "description": "",
                            "url":         href or "",
                            "salary":      "No especificado",
                            "source":      "Indeed"
                        })
                except Exception:
                    continue

            await browser.close()
    except Exception:
        pass

    return results


async def scrape_occ(keywords, location="guadalajara"):
    results = []
    kw_slug  = keywords.lower().replace(" ", "-")
    loc_slug = location.lower().replace(" ", "-")
    url = f"https://www.occ.com.mx/empleos/de-{kw_slug}/en-{loc_slug}/"

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(user_agent=UA)
            page    = await context.new_page()

            await page.goto(url, timeout=20000)
            await _delay()

            try:
                await page.wait_for_selector(".vacante-card, [class*='vacante']", timeout=8000)
            except Exception:
                await browser.close()
                return []

            cards = await page.query_selector_all(".vacante-card")
            if not cards:
                cards = await page.query_selector_all("[class*='vacante-card']")

            for card in cards[:10]:
                try:
                    title_el   = await card.query_selector("h2, h3, [class*='title']")
                    company_el = await card.query_selector("[class*='company'], [class*='empresa']")
                    loc_el     = await card.query_selector("[class*='location'], [class*='ubicacion'], [class*='ciudad']")
                    link_el    = await card.query_selector("a")

                    title   = (await title_el.inner_text()).strip()   if title_el   else ""
                    company = (await company_el.inner_text()).strip() if company_el else ""
                    loc     = (await loc_el.inner_text()).strip()     if loc_el     else ""
                    href    = await link_el.get_attribute("href")     if link_el    else ""

                    if href and not href.startswith("http"):
                        href = "https://www.occ.com.mx" + href

                    if title:
                        results.append({
                            "title":       title,
                            "company":     company,
                            "location":    loc,
                            "description": "",
                            "url":         href or "",
                            "salary":      "No especificado",
                            "source":      "OCC"
                        })
                except Exception:
                    continue

            await browser.close()
    except Exception:
        pass

    return results
