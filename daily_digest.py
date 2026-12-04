"""
AI News Aggregator — Daily GitHub README Digest
Scans all English RSS feeds in config.py, enriches full article text and
verified thumbnails, analyzes articles in batches with Groq, and renders
a clean editorial README.md + dated archive.
"""

import os
import json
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
MAX_PER_SOURCE = int(os.getenv("DIGEST_PER_SOURCE", "4"))
MAX_DIGEST_ARTICLES = int(os.getenv("DIGEST_MAX_ARTICLES", "45"))
BATCH_SIZE = 8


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
        resp = requests.get(url, headers=headers, timeout=8, allow_redirects=True)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "lxml")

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
            article["content"] = full_text[:3000]

        if not article.get("image_url"):
            og = soup.find("meta", property="og:image") or soup.find("meta", attrs={"name": "twitter:image"})
            if og and og.get("content"):
                article["image_url"] = urljoin(url, og["content"].strip())

    except Exception as exc:
        logger.debug(f"Full-article fetch skipped for {url}: {exc}")

    return article


def is_image_accessible(url: str | None) -> bool:
    """Verify that a thumbnail URL is publicly reachable and returns a real image."""
    if not url or not url.startswith(("http://", "https://")):
        return False
    lower = url.lower()
    if any(ext in lower for ext in (".svg", ".ico", "1x1", "pixel", "placeholder")):
        return False
    try:
        resp = requests.get(
            url,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4,
            stream=True,
            allow_redirects=True,
        )
        ctype = resp.headers.get("Content-Type", "").lower()
        clen = resp.headers.get("Content-Length")
        resp.close()
        if resp.status_code != 200 or not ctype.startswith("image/"):
            return False
        if clen and int(clen) < 2000:
            return False
        return True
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
            resp = requests.get(feed_url, headers=headers, timeout=10)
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
    """Scan all English RSS sources in config.py and collect a balanced mix."""
    from config import SITE_CONFIGS, USER_AGENTS

    rss_configs = [
        cfg for cfg in SITE_CONFIGS
        if cfg.get("rss_feeds") and cfg.get("language", "en") == "en"
    ]

    seen_urls: set[str] = set()
    buckets: list[list[dict]] = []

    for site in rss_configs:
        items = fetch_rss_with_requests(site, MAX_PER_SOURCE)
        unique_items = []
        for item in items:
            if item["source_url"] not in seen_urls:
                seen_urls.add(item["source_url"])
                unique_items.append(item)
        if unique_items:
            buckets.append(unique_items)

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

    headers = {"User-Agent": random.choice(USER_AGENTS)}
    for item in collected:
        site_cfg = item.pop("_site_config", {})
        enrich_full_article(item, site_cfg, headers)
        if not is_image_accessible(item.get("image_url")):
            item["image_url"] = None

    return collected


def analyze_batch_with_groq(batch: list[dict]) -> list[dict]:
    """Categorize, flag breaking news, and summarize a batch of articles in 1 Groq call."""
    from ai_processor import client, MODEL
    from config import VALID_CATEGORIES

    items_payload = [
        {
            "id": i,
            "source": a["source_name"],
            "hint": a.get("category_hint", "general"),
            "title": a["title"],
            "text": (a.get("content") or a["title"])[:1000],
        }
        for i, a in enumerate(batch)
    ]

    prompt = (
        "You are a news editor AI. For each article in the JSON list below, return:\n"
        f"- category: one of {json.dumps(VALID_CATEGORIES)}\n"
        "- is_breaking: boolean (true ONLY for major breaking events/crises/announcements)\n"
        "- summary_50w: a crisp, factual 40-55 word summary in active voice (no emojis or hashtags)\n\n"
        'Return ONLY a JSON object with key "results" containing a list of objects with keys '
        '"id", "category", "is_breaking", "summary_50w".\n\n'
        f"Articles:\n{json.dumps(items_payload, ensure_ascii=False)}"
    )

    for attempt in range(2):
        try:
            resp = client.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model=MODEL,
                temperature=0.2,
                max_tokens=2000,
                response_format={"type": "json_object"},
            )
            data = json.loads(resp.choices[0].message.content)
            by_id = {int(r["id"]): r for r in data.get("results", []) if "id" in r}

            for i, article in enumerate(batch):
                res = by_id.get(i, {})
                cat = res.get("category", article.get("category_hint", "general"))
                article["category"] = cat if cat in VALID_CATEGORIES else article.get("category_hint", "general")
                article["is_breaking"] = bool(res.get("is_breaking", False))
                summary = (res.get("summary_50w") or "").strip()
                if not summary:
                    words = (article.get("content") or article["title"]).split()[:45]
                    summary = " ".join(words) + ("..." if len(words) >= 45 else "")
                article["summary_50w"] = summary
            return batch

        except Exception as exc:
            logger.warning(f"Groq batch attempt {attempt + 1} failed: {exc}")
            time.sleep(3)

    # Fallback if Groq fails after retry
    for article in batch:
        article["category"] = article.get("category_hint", "general")
        article["is_breaking"] = False
        words = (article.get("content") or article["title"]).split()[:45]
        article["summary_50w"] = " ".join(words) + ("..." if len(words) >= 45 else "")
    return batch


def generate_executive_brief(articles: list[dict]) -> str:
    """Use Groq to create a 3-bullet top-level brief from today's headlines."""
    from ai_processor import client, MODEL

    if not articles:
        return "- No new articles were fetched in this run."

    headline_lines = "\n".join(
        f"- [{a['source_name']}] {a['title']} ({a.get('category', 'general')})"
        for a in articles[:25]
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

    now_ist = datetime.now(IST)
    logger.info("Starting daily news digest run...")

    articles = collect_diverse_articles()
    logger.info(f"Collected {len(articles)} articles across sources.")

    for start in range(0, len(articles), BATCH_SIZE):
        batch = articles[start:start + BATCH_SIZE]
        logger.info(f"Analyzing batch {start // BATCH_SIZE + 1} ({len(batch)} articles) with Groq...")
        analyze_batch_with_groq(batch)
        time.sleep(2)

    brief = generate_executive_brief(articles)
    markdown = build_markdown(articles, brief, now_ist)

    Path("README.md").write_text(markdown, encoding="utf-8")

    archive_dir = Path("archive")
    archive_dir.mkdir(exist_ok=True)
    archive_file = archive_dir / f"{now_ist.strftime('%Y-%m-%d')}.md"
    archive_file.write_text(markdown, encoding="utf-8")

    logger.info(f"Updated README.md and {archive_file}")


if __name__ == "__main__":
    main()