import asyncio
import httpx
import logging
import re
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Set
import os

from ..models.schemas import NewsResponse, NewsArticle

# Try to load dotenv if available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

logger = logging.getLogger(__name__)

class MarketNewsService:
    def __init__(self):
        self.newsapi_key = os.getenv("NEWSAPI_KEY")
        self.finnhub_key = os.getenv("FINNHUB_KEY")
        
        # Common stock tickers to look for in news
        self.stock_tickers = {
            # Major indices
            'SPY', 'QQQ', 'DIA', 'IWM', 'VIX',
            # Tech giants
            'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'META', 'NVDA', 'NFLX',
            # Financial
            'JPM', 'BAC', 'WFC', 'GS', 'C', 'MS', 'AXP', 'V', 'MA',
            # Healthcare
            'JNJ', 'PFE', 'UNH', 'ABBV', 'MRK', 'TMO', 'ABT', 'DHR',
            # Consumer
            'HD', 'WMT', 'PG', 'KO', 'PEP', 'NKE', 'MCD', 'SBUX',
            # Energy
            'XOM', 'CVX', 'COP', 'EOG', 'SLB', 'OXY',
            # Industrial
            'BA', 'CAT', 'GE', 'MMM', 'HON', 'UPS', 'FDX',
            # Communication
            'VZ', 'T', 'CMCSA', 'DIS', 'NFLX', 'TWTR',
            # Utilities
            'NEE', 'DUK', 'SO', 'AEP', 'EXC',
            # Real Estate
            'AMT', 'PLD', 'CCI', 'EQIX', 'PSA',
            # Materials
            'LIN', 'APD', 'SHW', 'ECL', 'DD',
            # Consumer Staples
            'KO', 'PEP', 'WMT', 'PG', 'CL', 'KMB',
            # Consumer Discretionary
            'AMZN', 'TSLA', 'HD', 'MCD', 'NKE', 'SBUX',
            # Sector ETFs
            'XLK', 'XLF', 'XLE', 'XLV', 'XLY', 'XLP', 'XLI', 'XLB', 'XLRE', 'XLU'
        }
        
        # Company names that map to tickers
        self.company_names = {
            'apple': 'AAPL', 'microsoft': 'MSFT', 'google': 'GOOGL', 'alphabet': 'GOOGL',
            'amazon': 'AMZN', 'tesla': 'TSLA', 'meta': 'META', 'facebook': 'META',
            'nvidia': 'NVDA', 'netflix': 'NFLX', 'jpmorgan': 'JPM', 'jpm': 'JPM',
            'bank of america': 'BAC', 'wells fargo': 'WFC', 'goldman sachs': 'GS',
            'johnson & johnson': 'JNJ', 'pfizer': 'PFE', 'unitedhealth': 'UNH',
            'home depot': 'HD', 'walmart': 'WMT', 'procter & gamble': 'PG',
            'coca cola': 'KO', 'pepsi': 'PEP', 'nike': 'NKE', 'mcdonalds': 'MCD',
            'starbucks': 'SBUX', 'exxon': 'XOM', 'chevron': 'CVX', 'boeing': 'BA',
            'caterpillar': 'CAT', 'general electric': 'GE', '3m': 'MMM',
            'verizon': 'VZ', 'at&t': 'T', 'comcast': 'CMCSA', 'disney': 'DIS',
            'twitter': 'TWTR', 'next era': 'NEE', 'duke energy': 'DUK',
            'american tower': 'AMT', 'prologis': 'PLD', 'crown castle': 'CCI',
            'equinix': 'EQIX', 'public storage': 'PSA', 'linde': 'LIN',
            'air products': 'APD', 'sherwin williams': 'SHW', 'ecolab': 'ECL',
            'dupont': 'DD', 'coca-cola': 'KO', 'pepsico': 'PEP',
            'procter & gamble': 'PG', 'colgate': 'CL', 'kimberly clark': 'KMB'
        }
    
    async def fetch_market_news(self, hours: int = 24) -> List[Dict[str, Any]]:
        """Fetch general market news and extract stock mentions"""
        articles = []
        
        # Try multiple sources
        tasks = []
        
        if self.newsapi_key:
            tasks.append(self._fetch_market_news_from_newsapi(hours))
        
        if self.finnhub_key:
            tasks.append(self._fetch_market_news_from_finnhub(hours))
        
        # Execute all tasks
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Combine results
        for result in results:
            if isinstance(result, Exception):
                logger.warning(f"Market news source failed: {result}")
                continue
            if result:
                articles.extend(result)
        
        # Remove duplicates and sort by date
        unique_articles = self._deduplicate_articles(articles)
        unique_articles.sort(key=lambda x: x['published_at'], reverse=True)
        
        return unique_articles
    
    async def _fetch_market_news_from_newsapi(self, hours: int) -> List[Dict[str, Any]]:
        """Fetch market news from NewsAPI"""
        try:
            async with httpx.AsyncClient() as client:
                # Search for general market/finance news
                search_terms = [
                    "stock market", "wall street", "trading", "investing",
                    "earnings", "quarterly results", "merger", "acquisition",
                    "IPO", "dividend", "stock split", "market analysis"
                ]
                
                all_articles = []
                
                for term in search_terms:
                    url = "https://newsapi.org/v2/everything"
                    params = {
                        "q": term,
                        "apiKey": self.newsapi_key,
                        "language": "en",
                        "sortBy": "publishedAt",
                        "pageSize": 50,
                        "from": (datetime.now() - timedelta(hours=hours)).isoformat()
                    }
                    
                    response = await client.get(url, params=params)
                    response.raise_for_status()
                    data = response.json()
                    
                    for article in data.get("articles", []):
                        if article.get("title") and article.get("publishedAt"):
                            all_articles.append({
                                "title": article["title"],
                                "source": article["source"]["name"],
                                "published_at": datetime.fromisoformat(
                                    article["publishedAt"].replace("Z", "+00:00")
                                ),
                                "url": article.get("url"),
                                "content": article.get("content", ""),
                                "description": article.get("description", "")
                            })
                
                logger.info(f"Fetched {len(all_articles)} market articles from NewsAPI")
                return all_articles
                
        except Exception as e:
            logger.error(f"Error fetching market news from NewsAPI: {e}")
            return []
    
    async def _fetch_market_news_from_finnhub(self, hours: int) -> List[Dict[str, Any]]:
        """Fetch market news from Finnhub"""
        try:
            async with httpx.AsyncClient() as client:
                url = "https://finnhub.io/api/v1/news"
                params = {
                    "category": "general",
                    "token": self.finnhub_key
                }
                
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()
                
                articles = []
                cutoff_time = datetime.now() - timedelta(hours=hours)
                
                for article in data:
                    if article.get("headline") and article.get("datetime"):
                        article_time = datetime.fromtimestamp(article["datetime"])
                        if article_time >= cutoff_time:
                            articles.append({
                                "title": article["headline"],
                                "source": article.get("source", "Finnhub"),
                                "published_at": article_time,
                                "url": article.get("url"),
                                "content": article.get("summary", ""),
                                "description": article.get("summary", "")
                            })
                
                logger.info(f"Fetched {len(articles)} market articles from Finnhub")
                return articles
                
        except Exception as e:
            logger.error(f"Error fetching market news from Finnhub: {e}")
            return []
    
    def extract_stock_mentions(self, text: str) -> Set[str]:
        """Extract stock tickers and company names from text"""
        mentioned_stocks = set()
        text_lower = text.lower()
        
        # Look for ticker symbols (3-5 uppercase letters)
        ticker_pattern = r'\b[A-Z]{3,5}\b'
        potential_tickers = re.findall(ticker_pattern, text)
        
        for ticker in potential_tickers:
            if ticker in self.stock_tickers:
                mentioned_stocks.add(ticker)
        
        # Look for company names
        for company_name, ticker in self.company_names.items():
            if company_name in text_lower:
                mentioned_stocks.add(ticker)
        
        return mentioned_stocks
    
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
    
    async def get_stock_sentiment_from_news(self, hours: int = 24) -> Dict[str, Dict[str, Any]]:
        """Get sentiment analysis for stocks mentioned in recent news"""
        # Fetch market news
        articles = await self.fetch_market_news(hours)
        
        # If no real news available, return empty dict
        if not articles:
            return {}
        
        # Track sentiment for each mentioned stock
        stock_sentiment = {}
        
        for article in articles:
            # Extract stock mentions from title and content
            title_mentions = self.extract_stock_mentions(article["title"])
            content_mentions = self.extract_stock_mentions(article.get("content", ""))
            description_mentions = self.extract_stock_mentions(article.get("description", ""))
            
            all_mentions = title_mentions | content_mentions | description_mentions
            
            for ticker in all_mentions:
                if ticker not in stock_sentiment:
                    stock_sentiment[ticker] = {
                        'ticker': ticker,
                        'articles': [],
                        'total_sentiment': 0.0,
                        'article_count': 0,
                        'last_updated': article['published_at']
                    }
                
                # Add article to stock's list
                stock_sentiment[ticker]['articles'].append({
                    'title': article['title'],
                    'source': article['source'],
                    'published_at': article['published_at'],
                    'url': article.get('url'),
                    'content': article.get('content', ''),
                    'description': article.get('description', '')
                })
                
                stock_sentiment[ticker]['article_count'] += 1
                stock_sentiment[ticker]['last_updated'] = max(
                    stock_sentiment[ticker]['last_updated'], 
                    article['published_at']
                )
        
        return stock_sentiment
