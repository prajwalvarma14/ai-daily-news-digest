"""
AI News Aggregator — Groq AI Processor
Handles categorization and summarization of scraped articles.
"""

import os
import json
import logging
from groq import Groq
from dotenv import load_dotenv
from config import VALID_CATEGORIES

load_dotenv()
logger = logging.getLogger(__name__)

# Initialize Groq client
YOUR_GROQ_API_KEY = os.getenv("YOUR_GROQ_API_KEY", "")
client = Groq(api_key=YOUR_GROQ_API_KEY)

MODEL = "llama-3.3-70b-versatile"


def categorize_article(headline: str, body_snippet: str, category_hint: str = "general") -> dict:
    """
    Use Groq to categorize an article and determine if it's breaking news.
    Returns: {"category": str, "is_breaking": bool}
    """
    prompt = f"""You are a news categorization AI. Analyze the following news article and return a JSON response.

Headline: {headline}
Content Preview: {body_snippet[:500]}
Source Category Hint: {category_hint}

Valid categories: {json.dumps(VALID_CATEGORIES)}

Rules:
1. Choose the MOST specific category from the valid list.
2. Set is_breaking=true ONLY if the news is about a very recent, significant event (disaster, major political event, crisis, major announcement).
3. Return ONLY valid JSON, no markdown.

Respond with exactly this JSON format:
{{"category": "chosen_category", "is_breaking": false}}"""

    try:
        response = client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model=MODEL,
            temperature=0.1,
            max_tokens=100,
            response_format={"type": "json_object"},
        )
        result = json.loads(response.choices[0].message.content)

        # Validate category
        if result.get("category") not in VALID_CATEGORIES:
            result["category"] = category_hint if category_hint in VALID_CATEGORIES else "general"
        if "is_breaking" not in result:
            result["is_breaking"] = False

        return result

    except Exception as e:
        logger.error(f"Groq categorization error: {e}")
        return {"category": category_hint, "is_breaking": False}


def summarize_article(headline: str, body: str) -> str:
    """
    Generate a 50-word engaging summary for the Reels/Shorts view.
    Returns: summary string
    """
    prompt = f"""You are a news summarization AI. Create an engaging, concise summary of exactly 50 words for this news article. 
The summary should be punchy, informative, and make the reader want to learn more — like a TikTok caption.

Headline: {headline}
Article: {body[:2000]}

Rules:
1. Exactly 50 words (+-5 words is acceptable).
2. Use active voice and strong verbs.
3. Include the most important facts.
4. Make it engaging and conversational.
5. Do NOT use hashtags or emojis.
6. Return ONLY the summary text, nothing else."""

    try:
        response = client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model=MODEL,
            temperature=0.7,
            max_tokens=150,
        )
        return response.choices[0].message.content.strip()

    except Exception as e:
        logger.error(f"Groq summarization error: {e}")
        # Fallback: return first 50 words of body
        words = body.split()[:50]
        return " ".join(words) + "..."


def translate_to_english(text: str, source_language: str) -> str:
    """
    Translate non-English text to English using Groq.
    """
    lang_names = {"hi": "Hindi", "te": "Telugu", "ml": "Malayalam", "mr": "Marathi"}
    lang_name = lang_names.get(source_language, source_language)

    prompt = f"""Translate the following {lang_name} news text to English. 
Maintain the journalistic tone and accuracy. Return ONLY the translated text.

Text: {text[:3000]}"""

    try:
        response = client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model=MODEL,
            temperature=0.3,
            max_tokens=2000,
        )
        return response.choices[0].message.content.strip()

    except Exception as e:
        logger.error(f"Groq translation error: {e}")
        return text


def process_article(headline: str, body: str, category_hint: str = "general", language: str = "en") -> dict:
    """
    Full AI processing pipeline for a single article.
    Returns dict with category, is_breaking, summary_50w, and translated fields.
    """
    # Step 1: Translate if non-English
    translated_headline = headline
    translated_body = body
    if language != "en":
        translated_headline = translate_to_english(headline, language)
        translated_body = translate_to_english(body, language)

    # Step 2: Categorize
    cat_result = categorize_article(translated_headline, translated_body, category_hint)

    # Step 3: Summarize
    summary = summarize_article(translated_headline, translated_body)

    return {
        "category": cat_result["category"],
        "is_breaking": cat_result["is_breaking"],
        "summary_50w": summary,
        "title": translated_headline if language != "en" else headline,
        "content": translated_body if language != "en" else body,
    }
