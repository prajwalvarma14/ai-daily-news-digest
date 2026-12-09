# AI Daily News Digest — Setup & Architecture

> Note: `README.md` is automatically overwritten daily with the latest news digest edition. This file documents how the project is structured, configured, and run.

## Architecture

- `run.py` — Main entry point to execute the scraper and digest pipeline.
- `daily_digest.py` — Generates the daily Markdown digest (`README.md` and `archive/YYYY-MM-DD.md`).
- `scraper.py` — Fetches and parses articles from RSS feeds and news sources (`requests`, `beautifulsoup4`, `feedparser`, `newspaper3k`, `playwright`).
- `ai_processor.py` — Summarizes and categorizes articles using Groq LLM (`groq`, `llama-3.3-70b-versatile`).
- `db.py` — Persists articles and metadata to Supabase (`supabase`).
- `config.py` — Loads environment variables and scraper configuration.
- `.github/workflows/` — GitHub Actions cron workflow that runs daily at 7:30 AM IST and commits the updated digest.

## Prerequisites

- Python 3.10+
- Groq API key ([console.groq.com](https://console.groq.com))
- Supabase project URL & service role key

## Local Setup

```bash
git clone https://github.com/prajwalvarma14/ai-daily-news-digest.git
cd ai-daily-news-digest

python -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` with your credentials:

```env
YOUR_GROQ_API_KEY=gsk_your_groq_api_key
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your_supabase_service_role_key
SCRAPE_INTERVAL_MINUTES=30
MAX_ARTICLES_PER_SOURCE=10
REQUEST_DELAY_SECONDS=2
LOG_LEVEL=INFO
```

## Running

```bash
# Run the full pipeline
python run.py

# Or generate only the daily digest
python daily_digest.py
```

## GitHub Actions Automation

Add `YOUR_GROQ_API_KEY`, `SUPABASE_URL`, and `SUPABASE_SERVICE_ROLE_KEY` as repository secrets in **Settings → Secrets and variables → Actions** to enable automated daily runs.
