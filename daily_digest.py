"""
AI News Aggregator — Daily GitHub README Digest
Scrapes a balanced mix of Indian & global RSS feeds, fetches full article
text and verified thumbnails, analyzes with Groq, and writes a clean editorial README.md.
"""

import os
import time
import random
import html
import logging
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urljoin
import requests
import feedparser
from bs4 import BeautifulSoup
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

IST = timezone(timedelta(hours=5, minutes=30))
MAX_PER_SOURCE = int(os.getenv("DIGEST_PER_SOURCE", "2"))
MAX_DIGEST_ARTICLES = int(os.getenv("DIGEST_MAX_ARTICLES", "14"))

PREFERRED_SOURCES = [
    "BBC News",
    "NDTV",
    "Hindustan Times",
    "Times of India",
    "The Hindu",
    "The Indian Express",
    "Gadgets 360",
    "Livemint",
    "The Economic Times",
    "Moneycontrol",
    "The Print",
    "ESPNcricinfo",
    "Firstpost",
    "News18",
]


def extract_image_url(entry) -> str | None:
    """Extract a thumbnail URL from an RSS entry if available."""
    if hasattr(entry, "media_content") and entry.media_content:
        url = entry.media_content[0].get("url")
        if url:
            return url
    if hasattr(entry, "enclosures") and entry.enclosures:
        for enc in entry.enclosures:
            if "image" in enc.get("type", "") and enc.get("href"):
                return enc.get("href")
    if hasattr(entry, "media_thumbnail") and entry.media_thumbnail:
        url = entry.media_thumbnail[0].get("url")
        if url:
            return url
    return None


def enrich_full_article(article: dict, site_config: dict, headers: dict) -> dict:
    """Fetch the full article page to extract complete body text and og:image."""
    url = article["source_url"]
    body_selector = site_config.get("selectors", {}).get("body")

    try:
        resp = requests.get(url, headers=headers, timeout=10, allow_redirects=True)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "lxml")

        # Try site-specific body selector first, then semantic article/paragraph fallback
        paragraphs: list[str] = []
        if body_selector:
            container = soup.select_one(body_selector)
            if container:
                paragraphs = [
                    p.get_text(" ", strip=True)
                    for p in container.find_all("p")
                    if len(p.get_text(strip=True)) > 30
                ]
                if not paragraphs:
                    text = container.get_text(" ", strip=True)
                    if len(text) > 100:
                        paragraphs = [text]

        if not paragraphs:
            article_tag = soup.find("article") or soup
            paragraphs = [
                p.get_text(" ", strip=True)
                for p in article_tag.find_all("p")
                if len(p.get_text(strip=True)) > 40
            ]

        full_text = " ".join(paragraphs).strip()
        if len(full_text) > len(article.get("content", "")):
            article["content"] = full_text[:4500]

        # Fill missing thumbnail from OpenGraph / Twitter meta tags
        if not article.get("image_url"):
            og = soup.find("meta", property="og:image") or soup.find("meta", attrs={"name": "twitter:image"})
            if og and og.get("content"):
                article["image_url"] = urljoin(url, og["content"].strip())

    except Exception as exc:
        logger.debug(f"Full-article fetch skipped for {url}: {exc}")

    return article


def is_image_accessible(url: str | None) -> bool:
    """Verify that a thumbnail URL is publicly reachable and returns an image."""
    if not url or not url.startswith(("http://", "https://")):
        return False
    try:
        resp = requests.get(
            url,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5,
            stream=True,
            allow_redirects=True,
        )
        ctype = resp.headers.get("Content-Type", "").lower()
        resp.close()
        return resp.status_code == 200 and ctype.startswith("image/")
    except Exception:
        return False


def fetch_rss_with_requests(site_config: dict, limit: int) -> list[dict]:
    """Fetch RSS feed via requests and parse entries with feedparser."""
    from config import USER_AGENTS

    articles: list[dict] = []
    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "application/rss+xml, application/xml, text/xml, */*",
    }

    for feed_url in site_config.get("rss_feeds", []):
        try:
            resp = requests.get(feed_url, headers=headers, timeout=12)
            resp.raise_for_status()
            feed = feedparser.parse(resp.content)

            for entry in feed.entries[:limit]:
                title = (entry.get("title") or "").strip()
                link = (entry.get("link") or "").strip()
                if not title or not link:
                    continue

                raw_content = ""
                if hasattr(entry, "content") and entry.content:
                    raw_content = entry.content[0].get("value", "")
                elif hasattr(entry, "summary"):
                    raw_content = entry.summary or ""

                clean_content = (
                    BeautifulSoup(raw_content, "lxml").get_text(separator=" ", strip=True)
                    if raw_content
                    else ""
                )

                articles.append({
                    "title": title,
                    "content": clean_content,
                    "source_url": link,
                    "source_name": site_config["name"],
                    "image_url": extract_image_url(entry),
                    "language": site_config.get("language", "en"),
                    "category_hint": site_config.get("category_hint", "general"),
                    "_site_config": site_config,
                })

            logger.info(f"[RSS] {site_config['name']}: fetched {len(articles)} items")
        except Exception as exc:
            logger.warning(f"[SKIP] {site_config.get('name')} ({feed_url}): {exc}")

    return articles


def collect_diverse_articles() -> list[dict]:
    """Collect a balanced mix of articles across multiple sources and enrich full text."""
    from config import SITE_CONFIGS, USER_AGENTS

    by_name = {c["name"]: c for c in SITE_CONFIGS if c.get("rss_feeds")}
    ordered_configs = [by_name[n] for n in PREFERRED_SOURCES if n in by_name]
    for cfg in SITE_CONFIGS:
        if cfg.get("rss_feeds") and cfg["name"] not in PREFERRED_SOURCES and cfg.get("language") == "en":
            ordered_configs.append(cfg)

    seen_urls: set[str] = set()
    buckets: list[list[dict]] = []

    for site in ordered_configs:
        items = fetch_rss_with_requests(site, MAX_PER_SOURCE)
        unique_items = []
        for item in items:
            if item["source_url"] not in seen_urls:
                seen_urls.add(item["source_url"])
                unique_items.append(item)
        if unique_items:
            buckets.append(unique_items)
        if len(buckets) >= 10:
            break

    collected: list[dict] = []
    idx = 0
    while len(collected) < MAX_DIGEST_ARTICLES:
        added_any = False
        for bucket in buckets:
            if idx < len(bucket) and len(collected) < MAX_DIGEST_ARTICLES:
                collected.append(bucket[idx])
                added_any = True
        if not added_any:
            break
        idx += 1

    # Enrich each selected article with full page text & verified thumbnail
    headers = {"User-Agent": random.choice(USER_AGENTS)}
    for item in collected:
        site_cfg = item.pop("_site_config", {})
        enrich_full_article(item, site_cfg, headers)
        if not is_image_accessible(item.get("image_url")):
            item["image_url"] = None

    return collected


def generate_executive_brief(articles: list[dict]) -> str:
    """Use Groq to create a 3-bullet top-level brief from today's headlines."""
    from ai_processor import client, MODEL

    if not articles:
        return "- No new articles were fetched in this run."

    headline_lines = "\n".join(
        f"- [{a['source_name']}] {a['title']} ({a.get('category', 'general')})"
        for a in articles
    )
    prompt = (
        "You are an editor writing a crisp daily news briefing.\n"
        "Based ONLY on the headlines below, write exactly 3 short bullet points "
        "summarizing the most important themes or stories today.\n"
        "Use plain Markdown bullets (`- ...`), no emojis, no extra intro or outro.\n\n"
        f"Headlines:\n{headline_lines}"
    )

    try:
        resp = client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model=MODEL,
            temperature=0.3,
            max_tokens=250,
        )
        return resp.choices[0].message.content.strip()
    except Exception as exc:
        logger.warning(f"Groq brief generation failed: {exc}")
        return "\n".join(f"- **{a['source_name']}:** {a['title']}" for a in articles[:3])


def render_story_card(article: dict) -> list[str]:
    """Render a clean HTML media card for a single news story."""
    cat = html.escape(article.get("category", "general").replace("_", " ").upper())
    source = html.escape(article["source_name"])
    title = html.escape(article["title"])
    url = html.escape(article["source_url"])
    summary = html.escape(article["summary_50w"])
    img = article.get("image_url")
    badge = " · <strong>BREAKING</strong>" if article.get("is_breaking") else ""

    if img:
        safe_img = html.escape(img)
        return [
            "<table>",
            "  <tr>",
            f'    <td width="190" valign="top"><a href="{url}"><img src="{safe_img}" width="180" alt="" /></a></td>',
            '    <td valign="top">',
            f"      <sub>{cat} · {source}{badge}</sub><br />",
            f'      <strong><a href="{url}">{title}</a></strong>',
            f"      <p>{summary}</p>",
            "    </td>",
            "  </tr>",
            "</table>",
            "",
        ]

    return [
        "<table>",
        "  <tr>",
        '    <td valign="top">',
        f"      <sub>{cat} · {source}{badge}</sub><br />",
        f'      <strong><a href="{url}">{title}</a></strong>',
        f"      <p>{summary}</p>",
        "    </td>",
        "  </tr>",
        "</table>",
        "",
    ]


def build_markdown(articles: list[dict], brief: str, now_ist: datetime) -> str:
    """Render an editorial, zero-emoji GitHub README with Mermaid chart, cards, and archive."""
    date_label = now_ist.strftime("%B %d, %Y")
    time_label = now_ist.strftime("%I:%M %p IST")
    sources = sorted({a["source_name"] for a in articles})

    by_category: dict[str, list[dict]] = {}
    for article in articles:
        cat = article.get("category", "general").replace("_", " ").title()
        by_category.setdefault(cat, []).append(article)

    featured = [a for a in articles if a.get("is_breaking")][:4]
    if len(featured) < 4:
        seen = {a["source_url"] for a in featured}
        for a in articles:
            if a["source_url"] not in seen:
                featured.append(a)
                seen.add(a["source_url"])
            if len(featured) == 4:
                break

    lines = [
        "# AI Daily News Digest",
        "",
        f"**Edition:** {date_label} · {time_label} &nbsp;|&nbsp; "
        f"**Stories:** {len(articles)} &nbsp;|&nbsp; "
        f"**Sources:** {len(sources)} &nbsp;|&nbsp; "
        "**Model:** Groq `llama-3.3-70b-versatile`",
        "",
        "> [!NOTE]",
        "> **Executive Brief**",
        *[f"> {line}" for line in brief.splitlines() if line.strip()],
        "",
        "## Coverage Breakdown",
        "",
        "```mermaid",
        "pie showData",
        f'    title Stories by Topic ({now_ist.strftime("%d %b %Y")})',
    ]
    for category, items in sorted(by_category.items()):
        lines.append(f'    "{category}" : {len(items)}')
    lines.extend([
        "```",
        "",
        "## Lead Stories",
        "",
    ])

    for article in featured:
        lines.extend(render_story_card(article))

    lines.extend(["## Browse by Category", ""])
    for category in sorted(by_category.keys()):
        items = by_category[category]
        lines.extend([
            "<details>",
            f"  <summary><strong>{html.escape(category)}</strong> ({len(items)} stories)</summary>",
            "",
        ])
        for a in items:
            lines.extend(render_story_card(a))
        lines.extend(["</details>", ""])

    source_summary = " · ".join(
        f"**{s}** ({sum(1 for a in articles if a['source_name'] == s)})"
        for s in sources
    )
    lines.extend([
        "## Edition Metadata",
        "",
        f"- **Sources:** {source_summary}",
        f"- **Archive:** [`archive/{now_ist.strftime('%Y-%m-%d')}.md`](archive/{now_ist.strftime('%Y-%m-%d')}.md)",
        "- **Schedule:** Automated daily at **7:30 AM IST** via GitHub Actions.",
        "",
    ])

    return "\n".join(lines)


def main() -> None:
    if not os.getenv("YOUR_GROQ_API_KEY"):
        raise RuntimeError("Missing YOUR_GROQ_API_KEY environment variable.")

    from ai_processor import process_article

    now_ist = datetime.now(IST)
    logger.info("Starting daily news digest run...")

    raw_articles = collect_diverse_articles()
    logger.info(f"Collected {len(raw_articles)} diverse articles.")

    processed: list[dict] = []
    for idx, article in enumerate(raw_articles, start=1):
        logger.info(
            f"Processing [{idx}/{len(raw_articles)}] ({article['source_name']}, "
            f"{len(article.get('content', ''))} chars): {article['title'][:55]}..."
        )
        ai_result = process_article(
            headline=article.get("title", ""),
            body=article.get("content", "") or article.get("title", ""),
            category_hint=article.get("category_hint", "general"),
            language=article.get("language", "en"),
        )
        article.update(ai_result)
        processed.append(article)
        time.sleep(1.5)

    brief = generate_executive_brief(processed)
    markdown = build_markdown(processed, brief, now_ist)

    Path("README.md").write_text(markdown, encoding="utf-8")

    archive_dir = Path("archive")
    archive_dir.mkdir(exist_ok=True)
    archive_file = archive_dir / f"{now_ist.strftime('%Y-%m-%d')}.md"
    archive_file.write_text(markdown, encoding="utf-8")

    logger.info(f"Updated README.md and {archive_file}")


if __name__ == "__main__":
    main()