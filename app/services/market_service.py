import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import logging

from ..models.schemas import PriceResponse, PriceData

logger = logging.getLogger(__name__)

class MarketService:
    def __init__(self):
        self.cache = {}
    
    async def fetch_prices(self, ticker: str, days: int = 7) -> PriceResponse:
        """Fetch price data for a ticker"""
        try:
            # Create ticker object
            stock = yf.Ticker(ticker)
            
            # Calculate date range
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days + 5)  # Add buffer for weekends
            
            # Fetch historical data
            hist = stock.history(start=start_date, end=end_date)
            
            if hist.empty:
                raise ValueError(f"No price data found for {ticker}")
            
            # Get current price (most recent close)
            current_price = hist['Close'].iloc[-1]
            
            # Calculate change percentage
            if len(hist) > 1:
                prev_close = hist['Close'].iloc[-2]
                change_percent = ((current_price - prev_close) / prev_close) * 100
            else:
                change_percent = 0.0
            
            # Convert to our format
            prices = []
            for date, row in hist.iterrows():
                prices.append(PriceData(
                    date=date,
                    open=float(row['Open']),
                    high=float(row['High']),
                    low=float(row['Low']),
                    close=float(row['Close']),
                    volume=int(row['Volume']),
                    adjusted_close=float(row['Close'])  # Simplified
                ))
            
            logger.info(f"Fetched {len(prices)} price points for {ticker}")
            
            return PriceResponse(
                ticker=ticker,
                prices=prices,
                current_price=float(current_price),
                change_percent=float(change_percent),
                fetched_at=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Error fetching prices for {ticker}: {e}")
            raise
    
    async def calculate_volatility(self, prices: List[PriceData], period: int = 14) -> float:
        """Calculate Average True Range (ATR) volatility"""
        if len(prices) < period + 1:
            return 0.0
        
        try:
            df = pd.DataFrame([{
                'high': p.high,
                'low': p.low,
                'close': p.close
            } for p in prices])
            
            # Calculate True Range
            df['prev_close'] = df['close'].shift(1)
            df['tr1'] = df['high'] - df['low']
            df['tr2'] = abs(df['high'] - df['prev_close'])
            df['tr3'] = abs(df['low'] - df['prev_close'])
            df['true_range'] = df[['tr1', 'tr2', 'tr3']].max(axis=1)
            
            # Calculate ATR
            atr = df['true_range'].rolling(window=period).mean().iloc[-1]
            
            return float(atr) if not pd.isna(atr) else 0.0
            
        except Exception as e:
            logger.error(f"Error calculating volatility: {e}")
            return 0.0
    
    async def calculate_returns(self, prices: List[PriceData]) -> List[float]:
        """Calculate daily returns"""
        if len(prices) < 2:
            return []
        
        returns = []
        for i in range(1, len(prices)):
            prev_close = prices[i-1].close
            curr_close = prices[i].close
            daily_return = (curr_close - prev_close) / prev_close
            returns.append(daily_return)
        
        return returns
    
    async def get_trend_direction(self, prices: List[PriceData]) -> str:
        """Determine trend direction based on recent price movement"""
        if len(prices) < 5:
            return "neutral"
        
        # Use last 5 days to determine trend
        recent_prices = [p.close for p in prices[-5:]]
        
        # Simple trend calculation
        first_price = recent_prices[0]
        last_price = recent_prices[-1]
        
        change_percent = ((last_price - first_price) / first_price) * 100
        
        if change_percent > 2:
            return "up"
        elif change_percent < -2:
            return "down"
        else:
            return "neutral"
