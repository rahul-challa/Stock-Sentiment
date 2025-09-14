import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import logging
import asyncio
import base64
from io import StringIO
import json

from ..models.schemas import (
    RiskResponse, RiskMetrics, NewsArticleWithSentiment, 
    TrendDirection, SentimentResponse, NewsResponse, PriceResponse
)

logger = logging.getLogger(__name__)

class RiskService:
    def __init__(self):
        pass
    
    async def calculate_risk_metrics(
        self, 
        ticker: str, 
        news_data: NewsResponse, 
        price_data: PriceResponse, 
        sentiment_data: SentimentResponse
    ) -> RiskResponse:
        """Calculate comprehensive risk metrics"""
        
        # Calculate volatility
        volatility = await self._calculate_volatility(price_data.prices)
        
        # Calculate ATR
        atr = await self._calculate_atr(price_data.prices)
        
        # Calculate sentiment pressure
        sentiment_pressure = await self._calculate_sentiment_pressure(sentiment_data)
        
        # Calculate news burstiness
        news_burstiness = await self._calculate_news_burstiness(news_data.articles)
        
        # Calculate Sentiment Risk Index (SRI)
        sri = await self._calculate_sri(
            sentiment_pressure, volatility, news_burstiness, len(news_data.articles)
        )
        
        # Determine risk level
        risk_level = await self._determine_risk_level(sri)
        
        # Determine trend direction
        trend_direction = await self._determine_trend_direction(price_data.prices)
        
        # Create news articles with sentiment
        news_articles_with_sentiment = await self._combine_news_sentiment(
            news_data.articles, sentiment_data.headlines
        )
        
        # Create risk metrics
        risk_metrics = RiskMetrics(
            volatility=volatility,
            atr=atr,
            sentiment_pressure=sentiment_pressure,
            news_burstiness=news_burstiness,
            sri=sri,
            risk_level=risk_level
        )
        
        return RiskResponse(
            ticker=ticker,
            sentiment_score=sentiment_data.overall_sentiment,
            sentiment_confidence=sentiment_data.confidence,
            sri=sri,
            risk_level=risk_level,
            volatility=volatility,
            atr=atr,
            news_count=len(news_data.articles),
            news_articles=news_articles_with_sentiment,
            trend_direction=TrendDirection(trend_direction),
            risk_metrics=risk_metrics,
            generated_at=datetime.now()
        )
    
    async def _calculate_volatility(self, prices: List) -> float:
        """Calculate price volatility using standard deviation of returns"""
        if len(prices) < 2:
            return 0.0
        
        try:
            # Calculate daily returns
            returns = []
            for i in range(1, len(prices)):
                prev_close = prices[i-1].close
                curr_close = prices[i].close
                daily_return = (curr_close - prev_close) / prev_close
                returns.append(daily_return)
            
            if not returns:
                return 0.0
            
            # Calculate standard deviation (annualized)
            volatility = np.std(returns) * np.sqrt(252)  # 252 trading days
            return float(volatility)
            
        except Exception as e:
            logger.error(f"Error calculating volatility: {e}")
            return 0.0
    
    async def _calculate_atr(self, prices: List) -> float:
        """Calculate Average True Range"""
        if len(prices) < 2:
            return 0.0
        
        try:
            true_ranges = []
            for i in range(1, len(prices)):
                high = prices[i].high
                low = prices[i].low
                prev_close = prices[i-1].close
                
                tr1 = high - low
                tr2 = abs(high - prev_close)
                tr3 = abs(low - prev_close)
                
                true_range = max(tr1, tr2, tr3)
                true_ranges.append(true_range)
            
            if not true_ranges:
                return 0.0
            
            # Calculate ATR (14-period average)
            period = min(14, len(true_ranges))
            atr = np.mean(true_ranges[-period:])
            return float(atr)
            
        except Exception as e:
            logger.error(f"Error calculating ATR: {e}")
            return 0.0
    
    async def _calculate_sentiment_pressure(self, sentiment_data: SentimentResponse) -> float:
        """Calculate weighted sentiment pressure"""
        if not sentiment_data.headlines:
            return 0.0
        
        try:
            # Weight by confidence
            weighted_scores = []
            total_confidence = 0.0
            
            for headline in sentiment_data.headlines:
                weight = headline.confidence
                weighted_scores.append(headline.score * weight)
                total_confidence += weight
            
            if total_confidence == 0:
                return 0.0
            
            # Calculate weighted average
            sentiment_pressure = sum(weighted_scores) / total_confidence
            return float(sentiment_pressure)
            
        except Exception as e:
            logger.error(f"Error calculating sentiment pressure: {e}")
            return 0.0
    
    async def _calculate_news_burstiness(self, articles: List) -> float:
        """Calculate news burstiness (concentration of news in time)"""
        if len(articles) < 2:
            return 0.0
        
        try:
            # Group articles by hour
            hourly_counts = {}
            for article in articles:
                hour_key = article.published_at.replace(minute=0, second=0, microsecond=0)
                hourly_counts[hour_key] = hourly_counts.get(hour_key, 0) + 1
            
            if not hourly_counts:
                return 0.0
            
            # Calculate coefficient of variation
            counts = list(hourly_counts.values())
            mean_count = np.mean(counts)
            std_count = np.std(counts)
            
            if mean_count == 0:
                return 0.0
            
            burstiness = std_count / mean_count
            return float(burstiness)
            
        except Exception as e:
            logger.error(f"Error calculating news burstiness: {e}")
            return 0.0
    
    async def _calculate_sri(
        self, 
        sentiment_pressure: float, 
        volatility: float, 
        news_burstiness: float, 
        news_count: int
    ) -> float:
        """Calculate Sentiment Risk Index"""
        try:
            # Normalize components (0-1 scale)
            sentiment_norm = (sentiment_pressure + 1) / 2  # -1,1 -> 0,1
            volatility_norm = min(volatility / 0.5, 1.0)  # Cap at 50% volatility
            burstiness_norm = min(news_burstiness / 2.0, 1.0)  # Cap burstiness
            news_volume_norm = min(news_count / 50.0, 1.0)  # Cap at 50 news items
            
            # Weighted combination
            sri = (
                0.4 * sentiment_norm +      # Sentiment weight
                0.3 * volatility_norm +     # Volatility weight
                0.2 * burstiness_norm +     # Burstiness weight
                0.1 * news_volume_norm      # News volume weight
            )
            
            return float(sri)
            
        except Exception as e:
            logger.error(f"Error calculating SRI: {e}")
            return 0.0
    
    async def _determine_risk_level(self, sri: float) -> str:
        """Determine risk level based on SRI"""
        if sri >= 0.8:
            return "critical"
        elif sri >= 0.6:
            return "high"
        elif sri >= 0.4:
            return "medium"
        else:
            return "low"
    
    async def _determine_trend_direction(self, prices: List) -> str:
        """Determine trend direction"""
        if len(prices) < 5:
            return "neutral"
        
        try:
            # Use last 5 days
            recent_prices = [p.close for p in prices[-5:]]
            first_price = recent_prices[0]
            last_price = recent_prices[-1]
            
            change_percent = ((last_price - first_price) / first_price) * 100
            
            if change_percent > 2:
                return "up"
            elif change_percent < -2:
                return "down"
            else:
                return "neutral"
                
        except Exception as e:
            logger.error(f"Error determining trend: {e}")
            return "neutral"
    
    async def _combine_news_sentiment(
        self, 
        articles: List, 
        sentiment_headlines: List
    ) -> List[NewsArticleWithSentiment]:
        """Combine news articles with sentiment scores"""
        combined = []
        
        # Create a mapping of headlines to sentiment scores
        sentiment_map = {}
        for sentiment in sentiment_headlines:
            sentiment_map[sentiment.headline] = sentiment
        
        for article in articles:
            # Find matching sentiment score
            sentiment_score = sentiment_map.get(article.title)
            
            if sentiment_score:
                combined.append(NewsArticleWithSentiment(
                    title=article.title,
                    source=article.source,
                    published_at=article.published_at,
                    url=article.url,
                    content=article.content,
                    sentiment_score=sentiment_score.score,
                    sentiment_confidence=sentiment_score.confidence,
                    top_contributing_tokens=sentiment_score.top_tokens
                ))
            else:
                # Default neutral sentiment
                combined.append(NewsArticleWithSentiment(
                    title=article.title,
                    source=article.source,
                    published_at=article.published_at,
                    url=article.url,
                    content=article.content,
                    sentiment_score=0.0,
                    sentiment_confidence=0.0,
                    top_contributing_tokens=[]
                ))
        
        return combined
    
    async def export_to_csv(self, risk_data: RiskResponse) -> str:
        """Export risk data to CSV format"""
        try:
            # Create CSV data
            csv_data = StringIO()
            
            # Write header
            csv_data.write("ticker,sentiment_score,sentiment_confidence,sri,risk_level,volatility,atr,news_count,trend_direction\n")
            
            # Write main data
            csv_data.write(f"{risk_data.ticker},{risk_data.sentiment_score},{risk_data.sentiment_confidence},"
                          f"{risk_data.sri},{risk_data.risk_level},{risk_data.volatility},{risk_data.atr},"
                          f"{risk_data.news_count},{risk_data.trend_direction}\n")
            
            # Write news articles
            csv_data.write("\n\nNews Articles:\n")
            csv_data.write("title,source,published_at,sentiment_score,sentiment_confidence\n")
            
            for article in risk_data.news_articles:
                csv_data.write(f'"{article.title}","{article.source}",{article.published_at.isoformat()},'
                              f"{article.sentiment_score},{article.sentiment_confidence}\n")
            
            return csv_data.getvalue()
            
        except Exception as e:
            logger.error(f"Error exporting to CSV: {e}")
            return ""
    
    async def export_to_pdf(self, risk_data: RiskResponse) -> str:
        """Export risk data to PDF format (simplified)"""
        try:
            # For now, return a JSON representation
            # In production, you'd use reportlab to create a proper PDF
            pdf_data = {
                "ticker": risk_data.ticker,
                "timestamp": risk_data.generated_at.isoformat(),
                "summary": {
                    "sentiment_score": risk_data.sentiment_score,
                    "sri": risk_data.sri,
                    "risk_level": risk_data.risk_level,
                    "volatility": risk_data.volatility,
                    "news_count": risk_data.news_count
                },
                "news_articles": [
                    {
                        "title": article.title,
                        "source": article.source,
                        "sentiment_score": article.sentiment_score,
                        "published_at": article.published_at.isoformat()
                    }
                    for article in risk_data.news_articles
                ]
            }
            
            return json.dumps(pdf_data, indent=2)
            
        except Exception as e:
            logger.error(f"Error exporting to PDF: {e}")
            return ""
