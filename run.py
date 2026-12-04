"""
AI News Aggregator — Main Runner
Orchestrates: Scrape → AI Process → Push to Supabase
Usage:
    python run.py                    # Scrape all sources
    python run.py --source "NDTV"    # Scrape single source
    python run.py --test             # Test mode (3 articles, no DB push)
"""

import sys
import argparse
import logging
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(f"scraper_{datetime.now().strftime('%Y%m%d')}.log"),
    ],
)
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description="AI News Aggregator Scraper")
    parser.add_argument("--source", type=str, help="Scrape a single source by name")
    parser.add_argument("--test", action="store_true", help="Test mode: scrape 3 articles, no DB push")
    parser.add_argument("--dry-run", action="store_true", help="Scrape and process, but don't push to DB")
    args = parser.parse_args()

    from config import SITE_CONFIGS
    from scraper import scrape_source, scrape_all_sources
    from ai_processor import process_article
    from db import insert_article, get_recent_article_urls

    logger.info("=" * 60)
    logger.info("AI News Aggregator -- Scraper Started")
    logger.info(f"Time: {datetime.now().isoformat()}")
    logger.info("=" * 60)

    # Step 1: Get already-scraped URLs to avoid duplicates
    existing_urls = set()
    if not args.test:
        existing_urls = get_recent_article_urls(hours=48)
        logger.info(f"[DB] Found {len(existing_urls)} existing articles in last 48h")

    # Step 2: Scrape
    raw_articles = []
    if args.source:
        # Find matching source config
        config = next((c for c in SITE_CONFIGS if c["name"].lower() == args.source.lower()), None)
        if not config:
            logger.error(f"[ERROR] Source '{args.source}' not found. Available: {[c['name'] for c in SITE_CONFIGS]}")
            sys.exit(1)
        raw_articles = scrape_source(config)
    else:
        raw_articles = scrape_all_sources()

    if args.test:
        raw_articles = raw_articles[:3]

    # Step 3: Deduplicate
    new_articles = [a for a in raw_articles if a.get("source_url") not in existing_urls]
    logger.info(f"[NEW] New articles after dedup: {len(new_articles)} / {len(raw_articles)}")

    # Step 4: AI Processing + DB Push
    success_count = 0
    error_count = 0

    for i, article in enumerate(new_articles):
        try:
            logger.info(f"[AI] Processing [{i+1}/{len(new_articles)}]: {article.get('title', '')[:60]}...")

            # AI processing (categorize + summarize)
            ai_result = process_article(
                headline=article.get("title", ""),
                body=article.get("content", ""),
                category_hint=article.get("category_hint", "general"),
                language=article.get("language", "en"),
            )

            # Merge AI results with scraped data
            article.update({
                "category": ai_result["category"],
                "is_breaking": ai_result["is_breaking"],
                "summary_50w": ai_result["summary_50w"],
                "title": ai_result.get("title", article["title"]),
                "content": ai_result.get("content", article["content"]),
            })

            # Push to DB
            if not args.test and not args.dry_run:
                if insert_article(article):
                    success_count += 1
                else:
                    error_count += 1
            else:
                logger.info(f"  [DRY RUN] Category: {article['category']} | Breaking: {article['is_breaking']}")
                logger.info(f"  [SUMMARY] {article['summary_50w'][:100]}...")
                success_count += 1

        except Exception as e:
            logger.error(f"[ERROR] Error processing article: {e}")
            error_count += 1

    # Step 5: Summary
    logger.info("=" * 60)
    logger.info("=== Scraping Complete ===")
    logger.info(f"  [OK] Success: {success_count}")
    logger.info(f"  [ERR] Errors:  {error_count}")
    logger.info(f"  [TOTAL] Total scraped: {len(raw_articles)}")
    logger.info(f"  [NEW] New articles: {len(new_articles)}")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
