import asyncio
import httpx
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import os

from ..models.schemas import NewsResponse, NewsArticle

# Try to load dotenv if available, otherwise use environment variables directly
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv not available, use system environment variables

logger = logging.getLogger(__name__)

class NewsService:
    def __init__(self):
        self.newsapi_key = os.getenv("NEWSAPI_KEY")
        self.finnhub_key = os.getenv("FINNHUB_KEY")
        self.yahoo_enabled = True  # Yahoo Finance doesn't require API key
        
    async def fetch_news(self, ticker: str, days: int = 7) -> NewsResponse:
        """Fetch news from multiple sources"""
        articles = []
        
        # Try multiple sources in parallel
        tasks = []
        
        if self.newsapi_key:
            tasks.append(self._fetch_from_newsapi(ticker, days))
        
        if self.finnhub_key:
            tasks.append(self._fetch_from_finnhub(ticker, days))
        
        if self.yahoo_enabled:
            tasks.append(self._fetch_from_yahoo(ticker, days))
        
        # Execute all tasks
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Combine results
        for result in results:
            if isinstance(result, Exception):
                logger.warning(f"News source failed: {result}")
                continue
            if result:
                articles.extend(result)
        
        # Remove duplicates and sort by date
        unique_articles = self._deduplicate_articles(articles)
        unique_articles.sort(key=lambda x: x['published_at'], reverse=True)
        
        return NewsResponse(
            ticker=ticker,
            articles=[NewsArticle(**article) for article in unique_articles],
            total_count=len(unique_articles),
            fetched_at=datetime.now()
        )
    
    async def _fetch_from_newsapi(self, ticker: str, days: int) -> List[Dict[str, Any]]:
        """Fetch news from NewsAPI"""
        try:
            async with httpx.AsyncClient() as client:
                url = "https://newsapi.org/v2/everything"
                params = {
                    "q": f"{ticker} stock",
                    "apiKey": self.newsapi_key,
                    "language": "en",
                    "sortBy": "publishedAt",
                    "pageSize": 100,
                    "from": (datetime.now() - timedelta(days=days)).isoformat()
                }
                
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()
                
                articles = []
                for article in data.get("articles", []):
                    if article.get("title") and article.get("publishedAt"):
                        articles.append({
                            "title": article["title"],
                            "source": article["source"]["name"],
                            "published_at": datetime.fromisoformat(
                                article["publishedAt"].replace("Z", "+00:00")
                            ),
                            "url": article.get("url"),
                            "content": article.get("content")
                        })
                
                logger.info(f"Fetched {len(articles)} articles from NewsAPI for {ticker}")
                return articles
                
        except Exception as e:
            logger.error(f"Error fetching from NewsAPI: {e}")
            return []
    
    async def _fetch_from_finnhub(self, ticker: str, days: int) -> List[Dict[str, Any]]:
        """Fetch news from Finnhub"""
        try:
            async with httpx.AsyncClient() as client:
                url = "https://finnhub.io/api/v1/company-news"
                params = {
                    "symbol": ticker,
                    "from": (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d"),
                    "to": datetime.now().strftime("%Y-%m-%d"),
                    "token": self.finnhub_key
                }
                
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()
                
                articles = []
                for article in data:
                    if article.get("headline") and article.get("datetime"):
                        articles.append({
                            "title": article["headline"],
                            "source": article.get("source", "Finnhub"),
                            "published_at": datetime.fromtimestamp(article["datetime"]),
                            "url": article.get("url"),
                            "content": article.get("summary")
                        })
                
                logger.info(f"Fetched {len(articles)} articles from Finnhub for {ticker}")
                return articles
                
        except Exception as e:
            logger.error(f"Error fetching from Finnhub: {e}")
            return []
    
    async def _fetch_from_yahoo(self, ticker: str, days: int) -> List[Dict[str, Any]]:
        """Fetch news from Yahoo Finance (web scraping)"""
        try:
            # This is a simplified implementation
            # In production, you'd use a proper web scraping library like BeautifulSoup
            # or a Yahoo Finance API wrapper
            logger.info(f"Yahoo Finance scraping not implemented for {ticker}")
            return []
            
        except Exception as e:
            logger.error(f"Error fetching from Yahoo Finance: {e}")
            return []
    
    def _deduplicate_articles(self, articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove duplicate articles based on title similarity"""
        seen_titles = set()
        unique_articles = []
        
        for article in articles:
            title = article["title"].lower().strip()
            if title not in seen_titles:
                seen_titles.add(title)
                unique_articles.append(article)
        
        return unique_articles
