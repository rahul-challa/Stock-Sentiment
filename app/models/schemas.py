from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum

class TrendDirection(str, Enum):
    UP = "up"
    DOWN = "down"
    NEUTRAL = "neutral"

class NewsArticle(BaseModel):
    title: str
    source: str
    published_at: datetime
    url: Optional[str] = None
    content: Optional[str] = None

class NewsResponse(BaseModel):
    ticker: str
    articles: List[NewsArticle]
    total_count: int
    fetched_at: datetime

class PriceData(BaseModel):
    date: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
    adjusted_close: Optional[float] = None

class PriceResponse(BaseModel):
    ticker: str
    prices: List[PriceData]
    current_price: float
    change_percent: float
    fetched_at: datetime

class SentimentScore(BaseModel):
    headline: str
    score: float
    confidence: float
    positive_prob: float
    negative_prob: float
    neutral_prob: float
    top_tokens: List[Dict[str, Any]]

class SentimentResponse(BaseModel):
    headlines: List[SentimentScore]
    overall_sentiment: float
    confidence: float
    model_used: str
    processed_at: datetime

class RiskMetrics(BaseModel):
    volatility: float
    atr: float
    sentiment_pressure: float
    news_burstiness: float
    sri: float  # Sentiment Risk Index
    risk_level: str  # low, medium, high, critical

class NewsArticleWithSentiment(NewsArticle):
    sentiment_score: float
    sentiment_confidence: float
    top_contributing_tokens: List[Dict[str, Any]]

class RiskResponse(BaseModel):
    ticker: str
    sentiment_score: float
    sentiment_confidence: float
    sri: float
    risk_level: str
    volatility: float
    atr: float
    news_count: int
    news_articles: List[NewsArticleWithSentiment]
    trend_direction: TrendDirection
    risk_metrics: RiskMetrics
    generated_at: datetime

class SnapshotResponse(BaseModel):
    ticker: str
    timestamp: str
    risk_data: RiskResponse

class ExportResponse(BaseModel):
    ticker: str
    format: str
    data: str  # Base64 encoded or raw data
    timestamp: str

class MarketOverviewItem(BaseModel):
    ticker: str
    sentiment_score: float
    sri: float
    news_count: int
    trend: TrendDirection

class TopSentimentResponse(BaseModel):
    bullish: List[MarketOverviewItem]
    bearish: List[MarketOverviewItem]
    generated_at: datetime
