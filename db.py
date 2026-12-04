"""
AI News Aggregator — Supabase Database Client
Uses httpx to call the Supabase REST API directly (PostgREST).
This avoids the heavy supabase-py SDK which has compatibility issues on Python 3.14.
"""

import os
import logging
from datetime import datetime, timedelta, timezone
import httpx
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

# PostgREST endpoint
REST_URL = f"{SUPABASE_URL}/rest/v1"

# Headers for service_role access (bypasses RLS)
HEADERS = {
    "apikey": SUPABASE_SERVICE_ROLE_KEY,
    "Authorization": f"Bearer {SUPABASE_SERVICE_ROLE_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=representation",
}


def article_exists(source_url: str) -> bool:
    """Check if an article with this source URL already exists."""
    try:
        resp = httpx.get(
            f"{REST_URL}/articles",
            params={"source_url": f"eq.{source_url}", "select": "id"},
            headers=HEADERS,
            timeout=10,
        )
        resp.raise_for_status()
        return len(resp.json()) > 0
    except Exception as e:
        logger.error(f"DB check error: {e}")
        return False


def insert_article(article_data: dict) -> bool:
    """
    Insert a processed article into the database using upsert.
    On conflict (source_url), it will update the existing row.
    """
    payload = {
        "title": article_data.get("title", ""),
        "content": article_data.get("content", ""),
        "summary_50w": article_data.get("summary_50w", ""),
        "category": article_data.get("category", "general"),
        "is_breaking": article_data.get("is_breaking", False),
        "source_name": article_data.get("source_name", ""),
        "source_url": article_data.get("source_url", ""),
        "image_url": article_data.get("image_url"),
        "author": article_data.get("author"),
        "language": article_data.get("language", "en"),
        "published_at": article_data.get("published_at"),
        "groq_processed": True,
        "metadata": article_data.get("metadata", {}),
    }

    try:
        resp = httpx.post(
            f"{REST_URL}/articles",
            json=payload,
            headers={
                **HEADERS,
                "Prefer": "return=representation,resolution=merge-duplicates",
            },
            params={"on_conflict": "source_url"},
            timeout=15,
        )
        resp.raise_for_status()

        if resp.status_code in (200, 201):
            logger.info(f"[OK] Inserted: {article_data.get('title', '')[:60]}...")
            return True
        return False

    except httpx.HTTPStatusError as e:
        logger.error(f"DB insert HTTP error ({e.response.status_code}): {e.response.text[:200]}")
        return False
    except Exception as e:
        logger.error(f"DB insert error: {e}")
        return False


def get_recent_article_urls(hours: int = 24) -> set:
    """Get all source URLs from the last N hours to skip already-scraped articles."""
    try:
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
        resp = httpx.get(
            f"{REST_URL}/articles",
            params={
                "select": "source_url",
                "scraped_at": f"gte.{cutoff}",
            },
            headers=HEADERS,
            timeout=15,
        )
        resp.raise_for_status()
        return {row["source_url"] for row in resp.json()}
    except Exception as e:
        logger.error(f"DB fetch error: {e}")
        return set()
