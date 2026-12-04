"""
AI News Aggregator — Site Configuration
Defines scraping targets for 33+ Indian news sources.
"""

METHOD_REQUESTS = "requests"
METHOD_PLAYWRIGHT = "playwright"
METHOD_RSS = "rss"

SITE_CONFIGS = [
    {
        "name": "NDTV", "base_url": "https://www.ndtv.com",
        "rss_feeds": ["https://feeds.feedburner.com/ndtvnews-top-stories"],
        "selectors": {"headline": "h1.sp-ttl", "body": "div.sp-cn", "image": "div.sp-cn img", "date": "span.pst-by_lnk span"},
        "method": METHOD_RSS, "language": "en", "category_hint": "general",
    },
    {
        "name": "Firstpost", "base_url": "https://www.firstpost.com",
        "rss_feeds": ["https://www.firstpost.com/rss/india.xml"],
        "selectors": {"headline": "h1.article-title", "body": "div.article-body", "image": "div.article-image img", "date": "div.article-date"},
        "method": METHOD_RSS, "language": "en", "category_hint": "general",
    },
    {
        "name": "India.com", "base_url": "https://www.india.com",
        "rss_feeds": ["https://www.india.com/news/feed/"],
        "selectors": {"headline": "h1.article-heading", "body": "div.content-area", "image": "div.post-thumbnail img", "date": "span.date-published"},
        "method": METHOD_RSS, "language": "en", "category_hint": "general",
    },
    {
        "name": "Zee News", "base_url": "https://zeenews.india.com",
        "rss_feeds": ["https://zeenews.india.com/rss/india-national-news.xml"],
        "selectors": {"headline": "h1.article-heading", "body": "div.article-content", "image": "div.article-image img", "date": "span.article-date"},
        "method": METHOD_RSS, "language": "en", "category_hint": "general",
    },
    {
        "name": "OneIndia", "base_url": "https://www.oneindia.com",
        "rss_feeds": ["https://www.oneindia.com/rss/news-fb.xml"],
        "selectors": {"headline": "h1.heading", "body": "div.article-content", "image": "div.article-image img", "date": "span.posted-on"},
        "method": METHOD_RSS, "language": "en", "category_hint": "general",
    },
    {
        "name": "Gadgets 360", "base_url": "https://www.gadgets360.com",
        "rss_feeds": ["https://www.gadgets360.com/rss/news"],
        "selectors": {"headline": "h1.content_title", "body": "div.content_text", "image": "div.fullimg img", "date": "span.dateline"},
        "method": METHOD_RSS, "language": "en", "category_hint": "tech",
    },
    {
        "name": "Hindustan Times", "base_url": "https://www.hindustantimes.com",
        "rss_feeds": ["https://www.hindustantimes.com/feeds/rss/india-news/rssfeed.xml"],
        "selectors": {"headline": "h1.hdg1", "body": "div.storyDetails", "image": "div.storyExpand img", "date": "span.dateTime"},
        "method": METHOD_RSS, "language": "en", "category_hint": "general",
    },
    {
        "name": "News18", "base_url": "https://www.news18.com",
        "rss_feeds": ["https://www.news18.com/commonfeeds/v1/eng/rss/india.xml"],
        "selectors": {"headline": "h1.article_heading", "body": "div.article_content", "image": "div.article_image img", "date": "span.article_schedule"},
        "method": METHOD_RSS, "language": "en", "category_hint": "general",
    },
    {
        "name": "BBC News", "base_url": "https://www.bbc.com",
        "rss_feeds": ["https://feeds.bbci.co.uk/news/rss.xml"],
        "selectors": {"headline": "h1#main-heading", "body": "article div[data-component='text-block']", "image": "article img", "date": "time"},
        "method": METHOD_RSS, "language": "en", "category_hint": "general",
    },
    {
        "name": "The Wire", "base_url": "https://thewire.in",
        "rss_feeds": ["https://thewire.in/feed"],
        "selectors": {"headline": "h1.title", "body": "div.post-content", "image": "div.featured-image img", "date": "span.date"},
        "method": METHOD_RSS, "language": "en", "category_hint": "general",
    },
    {
        "name": "Scroll.in", "base_url": "https://scroll.in",
        "rss_feeds": ["https://scroll.in/feed"],
        "selectors": {"headline": "h1.headline", "body": "div.article-body", "image": "div.article-image img", "date": "span.byline-date"},
        "method": METHOD_PLAYWRIGHT, "language": "en", "category_hint": "general",
    },
    {
        "name": "The Print", "base_url": "https://theprint.in",
        "rss_feeds": ["https://theprint.in/feed/"],
        "selectors": {"headline": "h1.entry-title", "body": "div.entry-content", "image": "div.featured-image img", "date": "time.entry-date"},
        "method": METHOD_RSS, "language": "en", "category_hint": "general",
    },
    {
        "name": "The Quint", "base_url": "https://www.thequint.com",
        "rss_feeds": ["https://www.thequint.com/rss"],
        "selectors": {"headline": "h1.story-title", "body": "div.story-element", "image": "div.story-image img", "date": "time.story-date"},
        "method": METHOD_PLAYWRIGHT, "language": "en", "category_hint": "general",
    },
    {
        "name": "The Hindu", "base_url": "https://www.thehindu.com",
        "rss_feeds": ["https://www.thehindu.com/news/national/feeder/default.rss"],
        "selectors": {"headline": "h1.title", "body": "div.article-body", "image": "picture img", "date": "span.publish-time"},
        "method": METHOD_REQUESTS, "language": "en", "category_hint": "general", "bypass_paywall": True,
    },
    {
        "name": "The Indian Express", "base_url": "https://indianexpress.com",
        "rss_feeds": ["https://indianexpress.com/feed/"],
        "selectors": {"headline": "h1.native_story_title", "body": "div.full-details", "image": "div.custom-caption img", "date": "span.date"},
        "method": METHOD_REQUESTS, "language": "en", "category_hint": "general", "bypass_paywall": True,
    },
    {
        "name": "Times of India", "base_url": "https://timesofindia.indiatimes.com",
        "rss_feeds": ["https://timesofindia.indiatimes.com/rssfeeds/-2128936835.cms"],
        "selectors": {"headline": "h1", "body": "div._s30J", "image": "div.wJnIp img", "date": "div._3Mkg- span"},
        "method": METHOD_RSS, "language": "en", "category_hint": "general",
    },
    {
        "name": "Moneycontrol", "base_url": "https://www.moneycontrol.com",
        "rss_feeds": ["https://www.moneycontrol.com/rss/latestnews.xml"],
        "selectors": {"headline": "h1.article_title", "body": "div.content_wrapper", "image": "div.article_image img", "date": "div.article_schedule"},
        "method": METHOD_RSS, "language": "en", "category_hint": "business",
    },
    {
        "name": "The Economic Times", "base_url": "https://economictimes.indiatimes.com",
        "rss_feeds": ["https://economictimes.indiatimes.com/rssfeedstopstories.cms"],
        "selectors": {"headline": "h1.artTitle", "body": "div.artText", "image": "div.artImg img", "date": "time.publish_on"},
        "method": METHOD_RSS, "language": "en", "category_hint": "business",
    },
    {
        "name": "Livemint", "base_url": "https://www.livemint.com",
        "rss_feeds": ["https://www.livemint.com/rss/news"],
        "selectors": {"headline": "h1.headline", "body": "div.mainArea", "image": "div.headpicArea img", "date": "span.articleInfo span"},
        "method": METHOD_RSS, "language": "en", "category_hint": "business",
    },
    {
        "name": "Business Standard", "base_url": "https://www.business-standard.com",
        "rss_feeds": ["https://www.business-standard.com/rss/home_page_top_stories.rss"],
        "selectors": {"headline": "h1.headline", "body": "div.story-content", "image": "div.lead-media img", "date": "span.date-text"},
        "method": METHOD_RSS, "language": "en", "category_hint": "business",
    },
    {
        "name": "Financial Express", "base_url": "https://www.financialexpress.com",
        "rss_feeds": ["https://www.financialexpress.com/feed/"],
        "selectors": {"headline": "h1.entry-title", "body": "div.entry-content", "image": "div.featured-image img", "date": "time.entry-date"},
        "method": METHOD_RSS, "language": "en", "category_hint": "business",
    },
    {
        "name": "Forbes India", "base_url": "https://www.forbesindia.com",
        "rss_feeds": ["https://www.forbesindia.com/rss/feed.xml"],
        "selectors": {"headline": "h1.article-title", "body": "div.article-body", "image": "div.article-image img", "date": "span.article-date"},
        "method": METHOD_RSS, "language": "en", "category_hint": "business",
    },
    {
        "name": "Aaj Tak", "base_url": "https://www.aajtak.in",
        "rss_feeds": ["https://www.aajtak.in/rss/feed.xml"],
        "selectors": {"headline": "h1", "body": "div.article-body", "image": "div.article-image img", "date": "span.article-date"},
        "method": METHOD_RSS, "language": "hi", "category_hint": "general",
    },
    {
        "name": "Dainik Bhaskar", "base_url": "https://www.bhaskar.com",
        "rss_feeds": ["https://www.bhaskar.com/rss-feed/1061"],
        "selectors": {"headline": "h1", "body": "div.article-content", "image": "div.article-image img", "date": "span.article-date"},
        "method": METHOD_RSS, "language": "hi", "category_hint": "general",
    },
    {
        "name": "Dainik Jagran", "base_url": "https://www.jagran.com",
        "rss_feeds": ["https://www.jagran.com/rss/news/national.xml"],
        "selectors": {"headline": "h1", "body": "div.article-content", "image": "div.article-image img", "date": "span.article-date"},
        "method": METHOD_RSS, "language": "hi", "category_hint": "general",
    },
    {
        "name": "Amar Ujala", "base_url": "https://www.amarujala.com",
        "rss_feeds": ["https://www.amarujala.com/rss/breaking-news.xml"],
        "selectors": {"headline": "h1", "body": "div.article-content", "image": "div.article-image img", "date": "span.article-date"},
        "method": METHOD_RSS, "language": "hi", "category_hint": "general",
    },
    {
        "name": "ABP Live", "base_url": "https://www.abplive.com",
        "rss_feeds": ["https://www.abplive.com/home/feed"],
        "selectors": {"headline": "h1", "body": "div.article-content", "image": "div.article-image img", "date": "span.article-date"},
        "method": METHOD_RSS, "language": "hi", "category_hint": "general",
    },
    {
        "name": "Eenadu", "base_url": "https://www.eenadu.net",
        "rss_feeds": [],
        "selectors": {"headline": "h1", "body": "div.article-content", "image": "div.article-image img", "date": "span.article-date"},
        "method": METHOD_REQUESTS, "language": "te", "category_hint": "general",
    },
    {
        "name": "Malayala Manorama", "base_url": "https://www.manoramaonline.com",
        "rss_feeds": ["https://www.manoramaonline.com/news.rss"],
        "selectors": {"headline": "h1", "body": "div.article-body", "image": "div.article-image img", "date": "span.article-date"},
        "method": METHOD_RSS, "language": "ml", "category_hint": "general",
    },
    {
        "name": "Lokmat", "base_url": "https://www.lokmat.com",
        "rss_feeds": ["https://www.lokmat.com/rss/"],
        "selectors": {"headline": "h1", "body": "div.article-content", "image": "div.article-image img", "date": "span.article-date"},
        "method": METHOD_RSS, "language": "mr", "category_hint": "general",
    },
    {
        "name": "Mathrubhumi", "base_url": "https://www.mathrubhumi.com",
        "rss_feeds": ["https://www.mathrubhumi.com/rss/news"],
        "selectors": {"headline": "h1", "body": "div.article-content", "image": "div.article-image img", "date": "span.article-date"},
        "method": METHOD_RSS, "language": "ml", "category_hint": "general",
    },
    {
        "name": "Mid Day", "base_url": "https://www.mid-day.com",
        "rss_feeds": ["https://www.mid-day.com/rss/top-stories.xml"],
        "selectors": {"headline": "h1", "body": "div.article-body", "image": "div.article-image img", "date": "span.article-date"},
        "method": METHOD_RSS, "language": "en", "category_hint": "entertainment",
    },
    {
        "name": "Cricbuzz", "base_url": "https://www.cricbuzz.com",
        "rss_feeds": [],
        "selectors": {"article_list": "a.cb-nws-hdln-ancr", "headline": "h1.nws-dtl-hdln", "body": "div.cb-nws-dtl-itms", "image": "div.nws-dtl-img img", "date": "span.cb-nws-time"},
        "method": METHOD_REQUESTS, "language": "en", "category_hint": "sports",
    },
    {
        "name": "ESPNcricinfo", "base_url": "https://www.espncricinfo.com",
        "rss_feeds": ["https://www.espncricinfo.com/rss/content/story/feeds/0.xml"],
        "selectors": {"headline": "h1", "body": "div.article-body", "image": "div.article-image img", "date": "span.article-date"},
        "method": METHOD_RSS, "language": "en", "category_hint": "sports",
    },
]

VALID_CATEGORIES = [
    "politics", "business", "tech", "sports", "entertainment",
    "national", "world", "science", "health", "education",
    "environment", "lifestyle", "opinion", "general",
]

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/125.0.0.0 Safari/537.36",
]
