"""
AI News Aggregator — Main Scraper Engine
Scrapes articles from 33+ sources using RSS, requests, or Playwright.
"""

import os
import time
import random
import logging
import feedparser
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from dotenv import load_dotenv
from config import SITE_CONFIGS, METHOD_RSS, METHOD_REQUESTS, METHOD_PLAYWRIGHT, USER_AGENTS

load_dotenv()
logger = logging.getLogger(__name__)

REQUEST_DELAY = int(os.getenv("REQUEST_DELAY_SECONDS", "2"))
MAX_ARTICLES = int(os.getenv("MAX_ARTICLES_PER_SOURCE", "10"))


def get_headers() -> dict:
    """Return request headers with a random User-Agent."""
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate",
        "Connection": "keep-alive",
        "Cache-Control": "no-cache",
    }


def scrape_rss(site_config: dict) -> list:
    """
    Scrape articles from RSS/Atom feeds (preferred method).
    Returns list of raw article dicts.
    """
    articles = []
    for feed_url in site_config.get("rss_feeds", []):
        try:
            feed = feedparser.parse(feed_url, agent=random.choice(USER_AGENTS))
            for entry in feed.entries[:MAX_ARTICLES]:
                # Extract image from media content or enclosures
                image_url = None
                if hasattr(entry, "media_content") and entry.media_content:
                    image_url = entry.media_content[0].get("url")
                elif hasattr(entry, "enclosures") and entry.enclosures:
                    for enc in entry.enclosures:
                        if "image" in enc.get("type", ""):
                            image_url = enc.get("href")
                            break
                # Parse thumbnail
                if not image_url and hasattr(entry, "media_thumbnail") and entry.media_thumbnail:
                    image_url = entry.media_thumbnail[0].get("url")

                # Parse published date
                published = None
                if hasattr(entry, "published_parsed") and entry.published_parsed:
                    published = datetime(*entry.published_parsed[:6]).isoformat()
                elif hasattr(entry, "updated_parsed") and entry.updated_parsed:
                    published = datetime(*entry.updated_parsed[:6]).isoformat()

                # Get full content or summary
                content = ""
                if hasattr(entry, "content") and entry.content:
                    content = entry.content[0].get("value", "")
                elif hasattr(entry, "summary"):
                    content = entry.summary or ""

                # Strip HTML from content
                if content:
                    soup = BeautifulSoup(content, "lxml")
                    content = soup.get_text(separator=" ", strip=True)

                article = {
                    "title": entry.get("title", "").strip(),
                    "content": content,
                    "source_url": entry.get("link", ""),
                    "source_name": site_config["name"],
                    "image_url": image_url,
                    "author": entry.get("author"),
                    "language": site_config["language"],
                    "published_at": published,
                    "category_hint": site_config.get("category_hint", "general"),
                }

                if article["title"] and article["source_url"]:
                    articles.append(article)

            logger.info(f"[RSS] [{site_config['name']}]: {len(articles)} articles from {feed_url}")
            time.sleep(1)  # Polite delay between feeds

        except Exception as e:
            logger.error(f"RSS error [{site_config['name']}] {feed_url}: {e}")

    return articles


def scrape_html(site_config: dict) -> list:
    """
    Scrape articles using requests + BeautifulSoup (for static/paywall sites).
    Fetches raw HTML before JavaScript execution — bypasses client-side paywalls.
    """
    articles = []
    selectors = site_config["selectors"]

    try:
        # First, get the homepage/section page to find article links
        response = requests.get(
            site_config["base_url"],
            headers=get_headers(),
            timeout=15,
            allow_redirects=True,
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")

        # Find article links
        article_selector = selectors.get("article_list", "a[href*='/news/'], a[href*='/article/'], a[href*='/story/']")
        links = soup.select(article_selector)

        if not links:
            # Broader fallback: find all links that look like articles
            links = soup.find_all("a", href=True)
            links = [l for l in links if any(kw in str(l.get("href", "")) for kw in ["/news/", "/article/", "/story/", "/india/", "/world/"])]

        seen_urls = set()
        for link in links[:MAX_ARTICLES]:
            href = link.get("href", "")
            if not href or href in seen_urls:
                continue

            # Make absolute URL
            if href.startswith("/"):
                href = site_config["base_url"].rstrip("/") + href
            elif not href.startswith("http"):
                continue

            seen_urls.add(href)

            try:
                time.sleep(REQUEST_DELAY)
                art_response = requests.get(href, headers=get_headers(), timeout=15)
                art_response.raise_for_status()

                art_soup = BeautifulSoup(art_response.text, "lxml")

                # Dismiss paywall/modal overlays by removing them from DOM
                for modal in art_soup.select("[class*='paywall'], [class*='modal'], [class*='popup'], [class*='overlay'], [id*='paywall'], [id*='modal']"):
                    modal.decompose()

                headline = ""
                headline_el = art_soup.select_one(selectors.get("headline", "h1"))
                if headline_el:
                    headline = headline_el.get_text(strip=True)

                body = ""
                body_el = art_soup.select(selectors.get("body", "article"))
                if body_el:
                    body = " ".join([el.get_text(separator=" ", strip=True) for el in body_el])

                image_url = None
                img_el = art_soup.select_one(selectors.get("image", "article img"))
                if img_el:
                    image_url = img_el.get("src") or img_el.get("data-src")

                date_str = None
                date_el = art_soup.select_one(selectors.get("date", "time"))
                if date_el:
                    date_str = date_el.get("datetime") or date_el.get_text(strip=True)

                if headline and body:
                    articles.append({
                        "title": headline,
                        "content": body[:5000],
                        "source_url": href,
                        "source_name": site_config["name"],
                        "image_url": image_url,
                        "language": site_config["language"],
                        "published_at": date_str,
                        "category_hint": site_config.get("category_hint", "general"),
                    })

            except Exception as e:
                logger.warning(f"Article fetch error [{site_config['name']}] {href}: {e}")

        logger.info(f"[HTML] [{site_config['name']}]: {len(articles)} articles")

    except Exception as e:
        logger.error(f"HTML scrape error [{site_config['name']}]: {e}")

    return articles


def scrape_playwright(site_config: dict) -> list:
    """
    Scrape JS-heavy sites using Playwright.
    Handles guest sign-in popups, modals, and dynamic content.
    """
    articles = []

    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent=random.choice(USER_AGENTS),
                viewport={"width": 1280, "height": 720},
            )
            page = context.new_page()

            # Navigate to site
            page.goto(site_config["base_url"], wait_until="domcontentloaded", timeout=30000)
            time.sleep(3)

            # Dismiss popups/modals/guest sign-in
            popup_selectors = [
                "button[class*='close']", "button[aria-label='Close']",
                "[class*='modal'] button", "[class*='popup'] button",
                "[class*='dismiss']", "[class*='skip']",
                "button:has-text('No Thanks')", "button:has-text('Maybe Later')",
                "button:has-text('Continue')", "button:has-text('Accept')",
                "[class*='gdpr'] button", "[class*='consent'] button",
            ]
            for sel in popup_selectors:
                try:
                    btn = page.query_selector(sel)
                    if btn and btn.is_visible():
                        btn.click()
                        time.sleep(0.5)
                except Exception:
                    pass

            # Get article links
            selectors = site_config["selectors"]
            article_selector = selectors.get("article_list", "a[href*='/news/'], a[href*='/article/']")
            link_elements = page.query_selector_all(article_selector)

            urls = []
            for el in link_elements[:MAX_ARTICLES]:
                href = el.get_attribute("href")
                if href:
                    if href.startswith("/"):
                        href = site_config["base_url"].rstrip("/") + href
                    if href.startswith("http"):
                        urls.append(href)

            # Visit each article
            for url in urls:
                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=20000)
                    time.sleep(2)

                    # Dismiss any new popups
                    for sel in popup_selectors[:4]:
                        try:
                            btn = page.query_selector(sel)
                            if btn and btn.is_visible():
                                btn.click()
                                time.sleep(0.3)
                        except Exception:
                            pass

                    headline = page.query_selector(selectors.get("headline", "h1"))
                    headline_text = headline.inner_text() if headline else ""

                    body_els = page.query_selector_all(selectors.get("body", "article p"))
                    body_text = " ".join([el.inner_text() for el in body_els]) if body_els else ""

                    image = page.query_selector(selectors.get("image", "article img"))
                    image_url = image.get_attribute("src") if image else None

                    if headline_text and body_text:
                        articles.append({
                            "title": headline_text.strip(),
                            "content": body_text[:5000],
                            "source_url": url,
                            "source_name": site_config["name"],
                            "image_url": image_url,
                            "language": site_config["language"],
                            "category_hint": site_config.get("category_hint", "general"),
                        })

                except Exception as e:
                    logger.warning(f"Playwright article error [{site_config['name']}] {url}: {e}")

            browser.close()

        logger.info(f"[PLAYWRIGHT] [{site_config['name']}]: {len(articles)} articles")

    except ImportError:
        logger.error("Playwright not installed. Run: pip install playwright && playwright install chromium")
    except Exception as e:
        logger.error(f"Playwright scrape error [{site_config['name']}]: {e}")

    return articles


def scrape_source(site_config: dict) -> list:
    """Route to the appropriate scraping method based on config."""
    method = site_config.get("method", METHOD_RSS)

    if method == METHOD_RSS and site_config.get("rss_feeds"):
        return scrape_rss(site_config)
    elif method == METHOD_PLAYWRIGHT:
        return scrape_playwright(site_config)
    else:
        return scrape_html(site_config)


def scrape_all_sources() -> list:
    """Scrape all configured sources and return combined raw articles."""
    all_articles = []

    for config in SITE_CONFIGS:
        logger.info(f"[SCRAPING] {config['name']}...")
        try:
            articles = scrape_source(config)
            all_articles.extend(articles)
            time.sleep(REQUEST_DELAY)
        except Exception as e:
            logger.error(f"Failed to scrape {config['name']}: {e}")

    logger.info(f"[TOTAL] Total raw articles scraped: {len(all_articles)}")
    return all_articles
