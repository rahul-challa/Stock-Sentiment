import asyncio
import logging
from typing import List, Dict, Any, Optional
import numpy as np
from datetime import datetime
import re

from ..models.schemas import SentimentResponse, SentimentScore

logger = logging.getLogger(__name__)

class SimpleSentimentService:
    """
    Simplified sentiment service that only uses VADER sentiment analysis
    This avoids the heavy ML dependencies that can cause compilation issues
    """
    
    def __init__(self):
        self.vader_analyzer = None
        self.initialized = False
    
    async def initialize(self):
        """Initialize the VADER sentiment analyzer"""
        try:
            logger.info("Initializing VADER sentiment analyzer...")
            
            # Try to import VADER
            try:
                from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
                self.vader_analyzer = SentimentIntensityAnalyzer()
                self.initialized = True
                logger.info("VADER sentiment analyzer initialized successfully")
            except ImportError:
                logger.warning("VADER not available, using basic sentiment analysis")
                self.initialized = False
                
        except Exception as e:
            logger.error(f"Failed to initialize sentiment analyzer: {e}")
            self.initialized = False
    
    async def score_headlines(self, headlines: List[str]) -> SentimentResponse:
        """Score sentiment for a list of headlines"""
        if not headlines:
            return SentimentResponse(
                headlines=[],
                overall_sentiment=0.0,
                confidence=0.0,
                model_used="none",
                processed_at=datetime.now()
            )
        
        sentiment_scores = []
        
        for headline in headlines:
            try:
                if self.initialized and self.vader_analyzer:
                    score = await self._score_with_vader(headline)
                else:
                    score = await self._score_basic(headline)
                
                sentiment_scores.append(score)
                
            except Exception as e:
                logger.error(f"Error scoring headline '{headline[:50]}...': {e}")
                # Fallback to neutral score
                sentiment_scores.append(SentimentScore(
                    headline=headline,
                    score=0.0,
                    confidence=0.0,
                    positive_prob=0.33,
                    negative_prob=0.33,
                    neutral_prob=0.34,
                    top_tokens=[]
                ))
        
        # Calculate overall sentiment
        if sentiment_scores:
            scores = [s.score for s in sentiment_scores]
            confidences = [s.confidence for s in sentiment_scores]
            
            overall_sentiment = np.mean(scores)
            overall_confidence = np.mean(confidences)
        else:
            overall_sentiment = 0.0
            overall_confidence = 0.0
        
        return SentimentResponse(
            headlines=sentiment_scores,
            overall_sentiment=float(overall_sentiment),
            confidence=float(overall_confidence),
            model_used="vader" if self.initialized else "basic",
            processed_at=datetime.now()
        )
    
    async def _score_with_vader(self, headline: str) -> SentimentScore:
        """Score sentiment using VADER"""
        try:
            scores = self.vader_analyzer.polarity_scores(headline)
            
            # Convert VADER scores to our format
            positive_prob = scores['pos']
            negative_prob = scores['neg']
            neutral_prob = scores['neu']
            
            # Calculate sentiment score (-1 to 1)
            sentiment_score = scores['compound']
            
            # Calculate confidence
            confidence = max(positive_prob, negative_prob, neutral_prob)
            
            # Extract top contributing tokens (simplified)
            top_tokens = await self._extract_top_tokens_vader(headline)
            
            return SentimentScore(
                headline=headline,
                score=float(sentiment_score),
                confidence=float(confidence),
                positive_prob=float(positive_prob),
                negative_prob=float(negative_prob),
                neutral_prob=float(neutral_prob),
                top_tokens=top_tokens
            )
            
        except Exception as e:
            logger.error(f"VADER scoring failed: {e}")
            # Fallback to basic scoring
            return await self._score_basic(headline)
    
    async def _score_basic(self, headline: str) -> SentimentScore:
        """Basic sentiment scoring using keyword matching"""
        try:
            # Simple keyword-based sentiment analysis
            positive_words = [
                'good', 'great', 'excellent', 'positive', 'up', 'rise', 'gain', 'profit',
                'success', 'strong', 'bullish', 'optimistic', 'growth', 'beat', 'surge',
                'rally', 'boom', 'breakthrough', 'milestone', 'record', 'high'
            ]
            
            negative_words = [
                'bad', 'terrible', 'negative', 'down', 'fall', 'loss', 'decline',
                'weak', 'bearish', 'pessimistic', 'crash', 'drop', 'miss', 'plunge',
                'crisis', 'concern', 'worry', 'risk', 'low', 'disappoint'
            ]
            
            headline_lower = headline.lower()
            
            positive_count = sum(1 for word in positive_words if word in headline_lower)
            negative_count = sum(1 for word in negative_words if word in headline_lower)
            
            # Calculate sentiment score
            if positive_count + negative_count == 0:
                sentiment_score = 0.0
                confidence = 0.0
            else:
                sentiment_score = (positive_count - negative_count) / (positive_count + negative_count)
                confidence = min(0.8, (positive_count + negative_count) / 10.0)  # Cap confidence
            
            # Calculate probabilities
            total_words = positive_count + negative_count
            if total_words == 0:
                positive_prob = 0.33
                negative_prob = 0.33
                neutral_prob = 0.34
            else:
                positive_prob = positive_count / total_words
                negative_prob = negative_count / total_words
                neutral_prob = 1.0 - positive_prob - negative_prob
            
            # Extract top contributing tokens
            top_tokens = await self._extract_top_tokens_basic(headline, positive_words, negative_words)
            
            return SentimentScore(
                headline=headline,
                score=float(sentiment_score),
                confidence=float(confidence),
                positive_prob=float(positive_prob),
                negative_prob=float(negative_prob),
                neutral_prob=float(neutral_prob),
                top_tokens=top_tokens
            )
            
        except Exception as e:
            logger.error(f"Basic scoring failed: {e}")
            # Return neutral score
            return SentimentScore(
                headline=headline,
                score=0.0,
                confidence=0.0,
                positive_prob=0.33,
                negative_prob=0.33,
                neutral_prob=0.34,
                top_tokens=[]
            )
    
    async def _extract_top_tokens_vader(self, headline: str) -> List[Dict[str, Any]]:
        """Extract top contributing tokens for VADER"""
        try:
            # Simple word-based analysis
            words = re.findall(r'\b\w+\b', headline.lower())
            
            top_tokens = []
            for i, word in enumerate(words[:10]):  # Top 10 words
                if len(word) > 2:  # Skip very short words
                    top_tokens.append({
                        "token": word,
                        "importance": 1.0 / (i + 1),  # Simple ranking
                        "position": i
                    })
            
            return top_tokens
            
        except Exception as e:
            logger.error(f"Error extracting VADER tokens: {e}")
            return []
    
    async def _extract_top_tokens_basic(self, headline: str, positive_words: List[str], negative_words: List[str]) -> List[Dict[str, Any]]:
        """Extract top contributing tokens for basic analysis"""
        try:
            words = re.findall(r'\b\w+\b', headline.lower())
            
            top_tokens = []
            for i, word in enumerate(words[:10]):  # Top 10 words
                if len(word) > 2:  # Skip very short words
                    importance = 0.0
                    if word in positive_words:
                        importance = 1.0
                    elif word in negative_words:
                        importance = -1.0
                    else:
                        importance = 0.1  # Neutral words get low importance
                    
                    top_tokens.append({
                        "token": word,
                        "importance": importance,
                        "position": i
                    })
            
            return top_tokens
            
        except Exception as e:
            logger.error(f"Error extracting basic tokens: {e}")
            return []
