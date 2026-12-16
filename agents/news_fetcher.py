"""
News Fetcher Agent
──────────────────
Fetches top news articles for each AFCAT category using NewsAPI.
Returns structured articles per category.
"""

import requests
from datetime import date, timedelta
from config import NEWS_API_KEY, CATEGORIES


NEWSAPI_URL = "https://newsapi.org/v2/everything"


def fetch_news_for_category(category_key: str, page_size: int = 5) -> list[dict]:
    """Fetch articles for a single category using its keywords."""
    category = CATEGORIES[category_key]
    keywords  = " OR ".join(category["keywords"][:4])  # top 4 keywords
    yesterday = (date.today() - timedelta(days=1)).isoformat()

    params = {
        "q":          keywords,
        "from":       yesterday,
        "sortBy":     "relevancy",
        "language":   "en",
        "pageSize":   page_size,
        "apiKey":     NEWS_API_KEY
    }

    try:
        response = requests.get(NEWSAPI_URL, params=params, timeout=10)
        response.raise_for_status()
        articles = response.json().get("articles", [])

        # Clean and return only what we need
        return [
            {
                "category":    category_key,
                "title":       a.get("title", ""),
                "description": a.get("description", ""),
                "content":     a.get("content", ""),
                "source":      a.get("source", {}).get("name", ""),
                "url":         a.get("url", ""),
                "published":   a.get("publishedAt", "")
            }
            for a in articles
            if a.get("title") and "[Removed]" not in a.get("title", "")
        ]

    except requests.RequestException as e:
        print(f"[News Fetcher] Error fetching {category_key}: {e}")
        return []


def fetch_all_news() -> dict[str, list[dict]]:
    """Fetch news for all 11 categories. Returns dict keyed by category."""
    all_news = {}

    for category_key in CATEGORIES:
        print(f"[News Fetcher] Fetching: {CATEGORIES[category_key]['label']}")
        articles = fetch_news_for_category(category_key)
        all_news[category_key] = articles
        print(f"  → {len(articles)} articles found")

    total = sum(len(v) for v in all_news.values())
    print(f"[News Fetcher] Total articles fetched: {total}")
    return all_news


if __name__ == "__main__":
    news = fetch_all_news()
    for cat, articles in news.items():
        print(f"\n{cat}:")
        for a in articles:
            print(f"  - {a['title']}")
