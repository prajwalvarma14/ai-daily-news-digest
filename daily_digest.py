"""
AI News Aggregator — Daily GitHub README Digest
Reuses config.py, scraper.py, and ai_processor.py to generate a daily
Groq-analyzed news briefing in README.md and archive/YYYY-MM-DD.md.
"""

import os
import time
import logging
from datetime import datetime, timezone, timedelta
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

IST = timezone(timedelta(hours=5, minutes=30))
MAX_ARTICLES_PER_FEED = int(os.getenv("DIGEST_PER_FEED", "3"))
MAX_DIGEST_ARTICLES = int(os.getenv("DIGEST_MAX_ARTICLES", "12"))


def collect_rss_articles() -> list[dict]:
    """Collect fresh articles from RSS-configured sources."""
    from config import SITE_CONFIGS
    from scraper import scrape_rss

    seen_urls: set[str] = set()
    collected: list[dict] = []

    rss_sources = [c for c in SITE_CONFIGS if c.get("rss_feeds")]
    for site in rss_sources:
        if len(collected) >= MAX_DIGEST_ARTICLES * 2:
            break
        try:
            items = scrape_rss(site)[:MAX_ARTICLES_PER_FEED]
            for item in items:
                url = item.get("source_url", "").strip()
                if url and url not in seen_urls and item.get("title"):
                    seen_urls.add(url)
                    collected.append(item)
        except Exception as exc:
            logger.warning(f"Skipping {site.get('name')}: {exc}")

    return collected[:MAX_DIGEST_ARTICLES]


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


def build_markdown(articles: list[dict], brief: str, now_ist: datetime) -> str:
    """Render the daily digest into clean GitHub-flavored Markdown."""
    date_label = now_ist.strftime("%B %d, %Y")
    time_label = now_ist.strftime("%I:%M %p IST")

    breaking = [a for a in articles if a.get("is_breaking")]
    by_category: dict[str, list[dict]] = {}
    for article in articles:
        cat = article.get("category", "general").replace("_", " ").title()
        by_category.setdefault(cat, []).append(article)

    lines = [
        "# AI Daily News Digest",
        "",
        f"> Automated daily news briefing scraped from Indian & global RSS feeds and analyzed with **Groq (`llama-3.3-70b-versatile`)**.  ",
        f"> **Last updated:** {date_label} at {time_label} | **Stories analyzed:** {len(articles)}",
        "",
        "## Today's Key Takeaways",
        "",
        brief,
        "",
    ]

    if breaking:
        lines.extend(["## Breaking & High-Priority Stories", ""])
        for a in breaking:
            lines.append(f"- **[{a['title']}]({a['source_url']})** (*{a['source_name']}*) — {a['summary_50w']}")
        lines.append("")

    lines.extend(["## Stories by Category", ""])
    for category in sorted(by_category.keys()):
        lines.extend([f"### {category}", ""])
        for a in by_category[category]:
            lines.append(f"- **[{a['title']}]({a['source_url']})** (*{a['source_name']}*)")
            lines.append(f"  {a['summary_50w']}")
        lines.append("")

    lines.extend([
        "## How It Works",
        "",
        "1. **Scrape (`scraper.py` & `config.py`):** Pulls latest stories from configured RSS feeds.",
        "2. **Analyze (`ai_processor.py`):** Sends each story to Groq for categorization, breaking-news detection, and 50-word summarization.",
        "3. **Publish (`daily_digest.py` & GitHub Actions):** Updates `README.md` and saves a dated copy in `archive/` daily.",
        "",
    ])

    return "\n".join(lines)


def main() -> None:
    if not os.getenv("YOUR_GROQ_API_KEY"):
        raise RuntimeError("Missing YOUR_GROQ_API_KEY environment variable.")

    from ai_processor import process_article

    now_ist = datetime.now(IST)
    logger.info("Starting daily news digest run...")

    raw_articles = collect_rss_articles()
    logger.info(f"Collected {len(raw_articles)} RSS articles.")

    processed: list[dict] = []
    for idx, article in enumerate(raw_articles, start=1):
        logger.info(f"Processing [{idx}/{len(raw_articles)}]: {article['title'][:60]}...")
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
