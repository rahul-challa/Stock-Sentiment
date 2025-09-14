from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn
from typing import List, Optional, Dict, Any
import asyncio
from datetime import datetime, timedelta
import logging

from .services.news_service import NewsService
from .services.market_service import MarketService
from .services.sentiment_service_simple import SimpleSentimentService as SentimentService
from .services.risk_service import RiskService
from .services.cache_service import CacheService
from .services.market_news_service import MarketNewsService
from .models.schemas import (
    NewsResponse, PriceResponse, SentimentResponse, 
    RiskResponse, SnapshotResponse, ExportResponse
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Stock Risk Monitor API",
    description="Real-time news sentiment analysis and stock risk monitoring",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
news_service = NewsService()
market_service = MarketService()
sentiment_service = SentimentService()
risk_service = RiskService()
cache_service = CacheService()
market_news_service = MarketNewsService()

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    await sentiment_service.initialize()
    logger.info("Stock Risk Monitor API started")

@app.get("/")
async def root():
    return {"message": "Stock Risk Monitor API", "status": "running"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.get("/news/{ticker}")
async def get_news(ticker: str, days: int = 7) -> NewsResponse:
    """Fetch news for a specific ticker"""
    try:
        cache_key = f"news_{ticker}_{days}"
        cached_data = await cache_service.get(cache_key)
        
        if cached_data:
            return NewsResponse(**cached_data)
        
        news_data = await news_service.fetch_news(ticker, days)
        await cache_service.set(cache_key, news_data.dict(), ttl=300)  # 5 min cache
        
        return news_data
    except Exception as e:
        logger.error(f"Error fetching news for {ticker}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/prices/{ticker}")
async def get_prices(ticker: str, days: int = 7) -> PriceResponse:
    """Fetch price data for a specific ticker"""
    try:
        cache_key = f"prices_{ticker}_{days}"
        cached_data = await cache_service.get(cache_key)
        
        if cached_data:
            return PriceResponse(**cached_data)
        
        price_data = await market_service.fetch_prices(ticker, days)
        await cache_service.set(cache_key, price_data.dict(), ttl=60)  # 1 min cache
        
        return price_data
    except Exception as e:
        logger.error(f"Error fetching prices for {ticker}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/score/headlines")
async def score_headlines(headlines: List[str]) -> SentimentResponse:
    """Score sentiment for a list of headlines"""
    try:
        sentiment_data = await sentiment_service.score_headlines(headlines)
        return sentiment_data
    except Exception as e:
        logger.error(f"Error scoring headlines: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/risk/{ticker}")
async def get_risk_analysis(ticker: str, days: int = 7) -> RiskResponse:
    """Get comprehensive risk analysis for a ticker"""
    try:
        cache_key = f"risk_{ticker}_{days}"
        cached_data = await cache_service.get(cache_key)
        
        if cached_data:
            return RiskResponse(**cached_data)
        
        # Fetch news and prices in parallel
        news_task = news_service.fetch_news(ticker, days)
        prices_task = market_service.fetch_prices(ticker, days)
        
        news_data, price_data = await asyncio.gather(news_task, prices_task)
        
        # Score sentiment
        headlines = [article['title'] for article in news_data.articles]
        sentiment_data = await sentiment_service.score_headlines(headlines)
        
        # Calculate risk metrics
        risk_data = await risk_service.calculate_risk_metrics(
            ticker, news_data, price_data, sentiment_data
        )
        
        await cache_service.set(cache_key, risk_data.dict(), ttl=300)
        
        return risk_data
    except Exception as e:
        logger.error(f"Error calculating risk for {ticker}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/market-overview")
async def get_market_overview() -> Dict[str, Any]:
    """Get sentiment overview for major indices and ETFs"""
    try:
        cache_key = "market_overview"
        cached_data = await cache_service.get(cache_key)
        
        if cached_data:
            return cached_data
        
        # Major indices and ETFs
        tickers = ["SPY", "QQQ", "DIA", "IWM", "XLK", "XLF", "XLE", "XLV", "XLY", "XLP", "XLI", "XLB", "XLRE", "XLU"]
        
        overview_data = {}
        for ticker in tickers:
            try:
                risk_data = await get_risk_analysis(ticker, 1)  # 1 day for overview
                overview_data[ticker] = {
                    "ticker": ticker,
                    "sentiment_score": risk_data.sentiment_score,
                    "sri": risk_data.sri,
                    "news_count": len(risk_data.news_articles),
                    "trend": risk_data.trend_direction
                }
            except Exception as e:
                logger.warning(f"Failed to get data for {ticker}: {str(e)}")
                continue
        
        await cache_service.set(cache_key, overview_data, ttl=300)
        return overview_data
    except Exception as e:
        logger.error(f"Error getting market overview: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/top-sentiment")
async def get_top_sentiment(limit: int = 10, hours: int = 24) -> Dict[str, Any]:
    """Get top sentiment leaders and laggards based on real news analysis"""
    try:
        logger.info(f"Getting top sentiment for limit={limit}, hours={hours}")
        
        cache_key = f"top_sentiment_{limit}_{hours}"
        cached_data = await cache_service.get(cache_key)
        
        if cached_data:
            logger.info("Returning cached data")
            return cached_data
        
        # Get stock sentiment from recent news
        logger.info("Fetching stock sentiment from news...")
        stock_sentiment_data = await market_news_service.get_stock_sentiment_from_news(hours)
        logger.info(f"Got {len(stock_sentiment_data)} stocks from news analysis")
        
        if not stock_sentiment_data:
            logger.warning("No stock sentiment data available")
            return {
                "bullish": [],
                "bearish": [],
                "total_analyzed": 0,
                "last_updated": datetime.now().isoformat()
            }
        
        # Process sentiment for each stock
        processed_stocks = []
        
        for ticker, data in stock_sentiment_data.items():
            logger.info(f"Processing {ticker} with {data['article_count']} articles")
            if data['article_count'] > 0:
                # Extract headlines for sentiment analysis
                headlines = [article['title'] for article in data['articles']]
                logger.info(f"Headlines for {ticker}: {headlines[:2]}...")
                
                try:
                    # Get sentiment scores
                    sentiment_response = await sentiment_service.score_headlines(headlines)
                    logger.info(f"Sentiment for {ticker}: {sentiment_response.overall_sentiment}")
                    
                    processed_stocks.append({
                        'ticker': ticker,
                        'sentiment_score': sentiment_response.overall_sentiment,
                        'confidence': sentiment_response.confidence,
                        'article_count': data['article_count'],
                        'last_updated': data['last_updated'].isoformat(),
                        'news_articles': data['articles'][:3]  # Top 3 articles
                    })
                except Exception as e:
                    logger.error(f"Error processing sentiment for {ticker}: {e}")
                    continue
        
        # Sort by sentiment score
        processed_stocks.sort(key=lambda x: x['sentiment_score'], reverse=True)
        
        # Get top bullish and bearish
        bullish = processed_stocks[:limit]
        bearish = processed_stocks[-limit:]
        bearish.reverse()  # Show worst first
        
        result = {
            "bullish": bullish,
            "bearish": bearish,
            "total_analyzed": len(processed_stocks),
            "last_updated": datetime.now().isoformat()
        }
        
        await cache_service.set(cache_key, result, ttl=300)  # 5 min cache
        return result
        
    except Exception as e:
        logger.error(f"Error getting top sentiment: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/snapshot/{ticker}")
async def get_snapshot(ticker: str, days: int = 7) -> SnapshotResponse:
    """Get a complete snapshot for a ticker"""
    try:
        risk_data = await get_risk_analysis(ticker, days)
        return SnapshotResponse(
            ticker=ticker,
            timestamp=datetime.now().isoformat(),
            risk_data=risk_data
        )
    except Exception as e:
        logger.error(f"Error creating snapshot for {ticker}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/export/{ticker}")
async def export_data(ticker: str, format: str = "csv", days: int = 7) -> ExportResponse:
    """Export data in various formats"""
    try:
        risk_data = await get_risk_analysis(ticker, days)
        
        if format.lower() == "csv":
            export_data = await risk_service.export_to_csv(risk_data)
        elif format.lower() == "pdf":
            export_data = await risk_service.export_to_pdf(risk_data)
        else:
            raise HTTPException(status_code=400, detail="Unsupported format")
        
        return ExportResponse(
            ticker=ticker,
            format=format,
            data=export_data,
            timestamp=datetime.now().isoformat()
        )
    except Exception as e:
        logger.error(f"Error exporting data for {ticker}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
