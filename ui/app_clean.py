import streamlit as st
import requests
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import numpy as np
from datetime import datetime, timedelta
import time
import json
from typing import Dict, List, Any, Optional

# Configure page
st.set_page_config(
    page_title="Stock Risk Monitor",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API Configuration
API_BASE_URL = "http://localhost:8001"

# Custom CSS - Dark Mode
st.markdown("""
<style>
    /* Dark theme base */
    .stApp {
        background-color: #0e1117;
        color: #fafafa;
    }
    
    .main .block-container {
        background-color: #0e1117;
        color: #fafafa;
    }
    
    /* Main layout */
    .main-header {
        font-size: 2rem;
        font-weight: 600;
        text-align: center;
        margin-bottom: 2rem;
        color: #fafafa;
        border-bottom: 2px solid #2d3748;
        padding-bottom: 1rem;
    }
    
    /* Dark metric cards */
    .metric-card {
        background: linear-gradient(135deg, #1a202c 0%, #2d3748 100%);
        border: 1px solid #4a5568;
        border-radius: 12px;
        padding: 1.5rem;
        margin: 0.5rem 0;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3);
        transition: all 0.3s ease;
    }
    
    .metric-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 15px rgba(0, 0, 0, 0.4);
        border-color: #68d391;
    }
    
    .metric-value {
        font-size: 2rem;
        font-weight: 700;
        color: #fafafa;
        margin: 0.5rem 0;
    }
    
    .metric-label {
        font-size: 0.9rem;
        color: #a0aec0;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin: 0;
    }
    
    /* Risk level colors */
    .risk-low {
        color: #68d391 !important;
    }
    
    .risk-medium {
        color: #f6ad55 !important;
    }
    
    .risk-high {
        color: #fc8181 !important;
    }
    
    .risk-critical {
        color: #b794f6 !important;
    }
    
    /* Market tiles */
    .market-tile {
        background: linear-gradient(135deg, #1a202c 0%, #2d3748 100%);
        border: 1px solid #4a5568;
        border-radius: 12px;
        padding: 1.5rem;
        margin: 0.5rem 0;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3);
        transition: all 0.3s ease;
    }
    
    .market-tile:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 15px rgba(0, 0, 0, 0.4);
        border-color: #68d391;
    }
    
    .market-ticker {
        font-size: 1.2rem;
        font-weight: 700;
        color: #fafafa;
        margin-bottom: 0.5rem;
    }
    
    .market-value {
        font-size: 1.5rem;
        font-weight: 600;
        margin: 0.5rem 0;
    }
    
    /* Sentiment tiles */
    .sentiment-tile {
        background: linear-gradient(135deg, #1a202c 0%, #2d3748 100%);
        border: 1px solid #4a5568;
        border-radius: 12px;
        padding: 1rem;
        margin: 0.5rem 0;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3);
        transition: all 0.3s ease;
    }
    
    .sentiment-tile:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 15px rgba(0, 0, 0, 0.4);
    }
    
    .sentiment-tile.bullish {
        border-left: 4px solid #68d391;
    }
    
    .sentiment-tile.bearish {
        border-left: 4px solid #fc8181;
    }
    
    .bullish {
        background: linear-gradient(135deg, #68d391 0%, #9ae6b4 100%);
        color: #1a202c;
    }
    
    .bearish {
        background: linear-gradient(135deg, #fc8181 0%, #fbb6ce 100%);
        color: #1a202c;
    }
    
    /* Section headers */
    .section-header {
        font-size: 1.5rem;
        font-weight: 600;
        color: #fafafa;
        margin: 2rem 0 1rem 0;
        border-bottom: 2px solid #4a5568;
        padding-bottom: 0.5rem;
    }
    
    /* Status indicators */
    .status-indicator {
        display: inline-block;
        width: 12px;
        height: 12px;
        border-radius: 50%;
        margin-right: 0.5rem;
    }
    
    .status-healthy {
        background-color: #68d391;
    }
    
    .status-warning {
        background-color: #f6ad55;
    }
    
    .status-error {
        background-color: #fc8181;
    }
    
    /* Sidebar styling */
    .css-1d391kg {
        background-color: #1a202c;
        border-right: 1px solid #4a5568;
    }
    
    .css-1d391kg .stSelectbox > div > div {
        background-color: #2d3748;
        color: #fafafa;
        border: 1px solid #4a5568;
    }
    
    .css-1d391kg .stButton > button {
        background-color: #4299e1;
        color: #fafafa;
        border: none;
        border-radius: 6px;
        padding: 0.5rem 1rem;
        font-weight: 600;
    }
    
    .css-1d391kg .stButton > button:hover {
        background-color: #3182ce;
    }
    
    /* Info boxes */
    .stInfo {
        background-color: #2b6cb0;
        border: 1px solid #3182ce;
        color: #fafafa;
    }
    
    .stError {
        background-color: #c53030;
        border: 1px solid #e53e3e;
        color: #fafafa;
    }
</style>
""", unsafe_allow_html=True)

def fetch_api_data(endpoint: str, params: Dict[str, Any] = None) -> Optional[Dict[str, Any]]:
    """Fetch data from API endpoint"""
    try:
        url = f"{API_BASE_URL}{endpoint}"
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"API Error: {str(e)}")
        return None

def format_sentiment_score(score: float) -> str:
    """Format sentiment score with color coding"""
    if score > 0.1:
        return f"<span style='color: #68d391; font-weight: bold;'>{score:.3f}</span>"
    elif score < -0.1:
        return f"<span style='color: #fc8181; font-weight: bold;'>{score:.3f}</span>"
    else:
        return f"<span style='color: gray;'>{score:.3f}</span>"

def get_risk_color(risk_level: str) -> str:
    """Get color for risk level"""
    colors = {
        "low": "#68d391",
        "medium": "#f6ad55",
        "high": "#fc8181",
        "critical": "#b794f6"
    }
    return colors.get(risk_level.lower(), "#a0aec0")

def create_sri_gauge(sri: float) -> go.Figure:
    """Create SRI gauge chart"""
    fig = go.Figure(go.Indicator(
        mode = "gauge+number+delta",
        value = sri,
        domain = {'x': [0, 1], 'y': [0, 1]},
        title = {'text': "Sentiment Risk Index"},
        delta = {'reference': 0.5},
        gauge = {
            'axis': {'range': [None, 1], 'tickcolor': "#fafafa"},
            'bar': {'color': "#4299e1"},
            'steps': [
                {'range': [0, 0.3], 'color': "#68d391"},
                {'range': [0.3, 0.7], 'color': "#f6ad55"},
                {'range': [0.7, 1], 'color': "#fc8181"}
            ],
            'threshold': {
                'line': {'color': "#fafafa", 'width': 4},
                'thickness': 0.75,
                'value': 0.5
            }
        }
    ))
    
    fig.update_layout(
        paper_bgcolor="#0e1117",
        plot_bgcolor="#0e1117",
        font_color="#fafafa",
        height=300
    )
    
    return fig

def main():
    # Header
    st.markdown("""
    <div class="main-header">
        Stock Risk Monitor
    </div>
    """, unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.markdown("### Configuration")
        
        # Ticker input
        ticker = st.text_input(
            "Enter Stock Ticker",
            value="AAPL",
            help="Enter a valid stock ticker symbol (e.g., AAPL, MSFT, GOOGL)"
        ).upper()
        
        # Time range
        time_range = st.selectbox(
            "Analysis Period",
            options=[1, 3, 7, 14, 30],
            index=2,
            format_func=lambda x: f"{x} days"
        )
        
        # Refresh button
        if st.button("Refresh Data"):
            st.rerun()
    
    # API Status Check
    api_status = fetch_api_data("/health")
    if api_status:
        st.markdown("""
        <div style="text-align: center; margin-bottom: 1rem;">
            <span class="status-indicator status-healthy"></span>
            <span style="color: #68d391; font-weight: 600;">API Connected</span>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style="text-align: center; margin-bottom: 1rem;">
            <span class="status-indicator status-error"></span>
            <span style="color: #e74c3c; font-weight: 600;">API Disconnected</span>
        </div>
        """, unsafe_allow_html=True)
    
    # Main content
    if not ticker:
        st.info("Please enter a ticker symbol in the sidebar to get started.")
        return
    
    # Market Overview - Independent of search
    col1, col2 = st.columns([4, 1])
    
    with col1:
        st.markdown('<div class="section-header">Market Overview</div>', unsafe_allow_html=True)
    
    with col2:
        if st.button("Refresh Market", key="refresh_market"):
            st.rerun()
    
    # Fetch real market data for major indices
    major_indices = ["SPY", "QQQ", "DIA", "IWM", "XLK"]
    cols = st.columns(5)
    
    # Show loading state
    with st.spinner("Loading market data..."):
        for i, index in enumerate(major_indices):
            with cols[i]:
                # Fetch individual risk data for each index
                risk_data = fetch_api_data(f"/risk/{index}", {"days": 1})
                
                if risk_data:
                    sentiment_score = risk_data.get('sentiment_score', 0)
                    news_count = risk_data.get('news_count', 0)
                    sri = risk_data.get('sri', 0)
                    risk_level = risk_data.get('risk_level', 'low')
                    
                    # Determine sentiment color and icon
                    if sentiment_score > 0.1:
                        sentiment_color = "#68d391"
                        sentiment_icon = "UP"
                    elif sentiment_score < -0.1:
                        sentiment_color = "#fc8181"
                        sentiment_icon = "DOWN"
                    else:
                        sentiment_color = "#a0aec0"
                        sentiment_icon = "NEUTRAL"
                    
                    # Risk level indicator
                    risk_colors = {
                        "low": "#68d391",
                        "medium": "#f6ad55", 
                        "high": "#fc8181",
                        "critical": "#b794f6"
                    }
                    risk_color = risk_colors.get(risk_level, "#a0aec0")
                    
                    st.markdown(f"""
                    <div class="market-tile">
                        <div class="market-ticker">{index}</div>
                        <div style="color: {sentiment_color}; font-size: 1.5rem; margin: 0.5rem 0;">{sentiment_icon}</div>
                        <div class="market-value" style="color: {sentiment_color};">{sentiment_score:.3f}</div>
                        <div style="font-size: 0.8rem; color: #a0aec0; margin: 0.25rem 0;">News: {news_count}</div>
                        <div style="font-size: 0.7rem; color: {risk_color}; font-weight: 600;">{risk_level.upper()}</div>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    # Show error state
                    st.markdown(f"""
                    <div class="market-tile">
                        <div class="market-ticker">{index}</div>
                        <div style="color: #fc8181; font-size: 1.5rem; margin: 0.5rem 0;">ERROR</div>
                        <div class="market-value" style="color: #fc8181;">Error</div>
                        <div style="font-size: 0.8rem; color: #a0aec0;">No data</div>
                    </div>
                    """, unsafe_allow_html=True)
    
    # Market Summary
    st.markdown("---")
    
    # Calculate overall market sentiment
    market_sentiment_data = []
    for index in major_indices:
        risk_data = fetch_api_data(f"/risk/{index}", {"days": 1})
        if risk_data:
            market_sentiment_data.append(risk_data.get('sentiment_score', 0))
    
    if market_sentiment_data:
        avg_sentiment = sum(market_sentiment_data) / len(market_sentiment_data)
        if avg_sentiment > 0.1:
            market_status = "Bullish"
            market_color = "#68d391"
            market_icon = "UP"
        elif avg_sentiment < -0.1:
            market_status = "Bearish"
            market_color = "#fc8181"
            market_icon = "DOWN"
        else:
            market_status = "Neutral"
            market_color = "#a0aec0"
            market_icon = "NEUTRAL"
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown(f"""
            <div class="metric-card">
                <p class="metric-label">Overall Market Sentiment</p>
                <p class="metric-value" style="color: {market_color};">{market_icon} {market_status}</p>
                <p style="font-size: 0.8rem; color: #a0aec0; margin: 0;">Average: {avg_sentiment:.3f}</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"""
            <div class="metric-card">
                <p class="metric-label">Indices Analyzed</p>
                <p class="metric-value" style="color: #4299e1;">{len(market_sentiment_data)}</p>
                <p style="font-size: 0.8rem; color: #a0aec0; margin: 0;">Major indices</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            st.markdown(f"""
            <div class="metric-card">
                <p class="metric-label">Market Status</p>
                <p class="metric-value" style="color: {market_color};">{market_status.upper()}</p>
                <p style="font-size: 0.8rem; color: #a0aec0; margin: 0;">Real-time data</p>
            </div>
            """, unsafe_allow_html=True)
    
    else:
        st.error("Market Overview Unavailable")
        st.markdown("""
        **Possible reasons:**
        - Backend API not running (should be on port 8001)
        - Network connectivity issues
        - API service temporarily unavailable
        
        **To fix:**
        1. Ensure backend is running: `python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload`
        2. Check if port 8001 is accessible
        3. Verify API health at: http://localhost:8001/health
        """)
    
    st.markdown("---")
    
    # Top Bullish and Bearish Stocks - Real-time News Analysis
    col1, col2 = st.columns([4, 1])
    
    with col1:
        st.markdown('<div class="section-header">Real-time Stock Sentiment (News-Driven)</div>', unsafe_allow_html=True)
    
    with col2:
        if st.button("Refresh Analysis", key="refresh_stocks"):
            st.rerun()
    
    # Time range selector for news analysis
    col1, col2, col3, col4 = st.columns([2, 2, 1, 1])
    
    with col1:
        hours = st.selectbox(
            "News Time Range",
            options=[6, 12, 24, 48],
            index=2,
            format_func=lambda x: f"Last {x} hours"
        )
    
    with col2:
        limit = st.selectbox(
            "Top Results",
            options=[5, 10, 15, 20],
            index=0,
            format_func=lambda x: f"Top {x}"
        )
    
    with col3:
        auto_refresh = st.checkbox("Auto Refresh", value=False, help="Automatically refresh every 5 minutes")
    
    with col4:
        if auto_refresh:
            st.markdown("Auto-refreshing")
            # Auto-refresh every 5 minutes
            import time
            time.sleep(300)
            st.rerun()
        else:
            st.markdown("Manual")
    
    # Fetch real-time sentiment data from news
    with st.spinner(f"Analyzing news sentiment from last {hours} hours..."):
        sentiment_data = fetch_api_data("/top-sentiment", {"limit": limit, "hours": hours})
    
    if sentiment_data and sentiment_data.get('total_analyzed', 0) > 0:
        bullish_stocks = sentiment_data.get('bullish', [])
        bearish_stocks = sentiment_data.get('bearish', [])
        total_analyzed = sentiment_data.get('total_analyzed', 0)
        last_updated = sentiment_data.get('last_updated', '')
        
        # Show analysis summary
        st.success(f"Analyzed {total_analyzed} stocks from recent news • Last updated: {last_updated[:19]}")
        
        col1, col2 = st.columns(2)
        
        # Top Bullish Stocks
        with col1:
            st.markdown("#### Top Bullish (Best Sentiment)")
            for i, stock in enumerate(bullish_stocks, 1):
                sentiment_score = stock.get('sentiment_score', 0)
                article_count = stock.get('article_count', 0)
                confidence = stock.get('confidence', 0)
                
                # Determine color based on sentiment
                if sentiment_score > 0.2:
                    sentiment_color = "#68d391"
                    sentiment_icon = "ROCKET"
                elif sentiment_score > 0.1:
                    sentiment_color = "#9ae6b4"
                    sentiment_icon = "UP"
                else:
                    sentiment_color = "#a0aec0"
                    sentiment_icon = "NEUTRAL"
                
                st.markdown(f"""
                <div class="sentiment-tile bullish">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <div>
                            <strong style="color: #fafafa; font-size: 1.1rem;">#{i} {stock['ticker']}</strong>
                            <div style="font-size: 0.8rem; color: #a0aec0; margin-top: 0.25rem;">
                                News: {article_count} • Confidence: {confidence:.2f}
                            </div>
                        </div>
                        <div style="text-align: right;">
                            <div style="color: {sentiment_color}; font-size: 1.2rem; font-weight: 700;">
                                {sentiment_icon} {sentiment_score:.3f}
                            </div>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
        
        # Top Bearish Stocks
        with col2:
            st.markdown("#### Top Bearish (Worst Sentiment)")
            for i, stock in enumerate(bearish_stocks, 1):
                sentiment_score = stock.get('sentiment_score', 0)
                article_count = stock.get('article_count', 0)
                confidence = stock.get('confidence', 0)
                
                # Determine color based on sentiment
                if sentiment_score < -0.2:
                    sentiment_color = "#fc8181"
                    sentiment_icon = "DOWN"
                elif sentiment_score < -0.1:
                    sentiment_color = "#fbb6ce"
                    sentiment_icon = "DOWN"
                else:
                    sentiment_color = "#a0aec0"
                    sentiment_icon = "NEUTRAL"
                
                st.markdown(f"""
                <div class="sentiment-tile bearish">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <div>
                            <strong style="color: #fafafa; font-size: 1.1rem;">#{i} {stock['ticker']}</strong>
                            <div style="font-size: 0.8rem; color: #a0aec0; margin-top: 0.25rem;">
                                News: {article_count} • Confidence: {confidence:.2f}
                            </div>
                        </div>
                        <div style="text-align: right;">
                            <div style="color: {sentiment_color}; font-size: 1.2rem; font-weight: 700;">
                                {sentiment_icon} {sentiment_score:.3f}
                            </div>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
        
        # Summary statistics
        st.markdown("---")
        
        bullish_count = len([s for s in bullish_stocks if s.get('sentiment_score', 0) > 0.1])
        bearish_count = len([s for s in bearish_stocks if s.get('sentiment_score', 0) < -0.1])
        neutral_count = total_analyzed - bullish_count - bearish_count
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Analyzed", total_analyzed)
        
        with col2:
            st.metric("Bullish", bullish_count, delta=f"{bullish_count/total_analyzed*100:.1f}%")
        
        with col3:
            st.metric("Bearish", bearish_count, delta=f"{bearish_count/total_analyzed*100:.1f}%")
        
        with col4:
            st.metric("Neutral", neutral_count, delta=f"{neutral_count/total_analyzed*100:.1f}%")
    
    else:
        st.error("Real-time News Analysis Unavailable")
        st.markdown("""
        **Possible reasons:**
        - News API keys not configured (NEWSAPI_KEY, FINNHUB_KEY)
        - API rate limits reached
        - No recent news articles found
        - News sources temporarily unavailable
        - Network connectivity issues
        - Backend service not running
        
        **To enable real-time analysis:**
        1. Configure news API keys in your environment
        2. Ensure backend is running on port 8001
        3. Check network connectivity
        4. Try refreshing the page
        """)
        
        st.info("Note: This system requires real news data to provide accurate sentiment analysis. No fake or sample data will be displayed.")
    
    st.markdown("---")
    
    # Individual Stock Analysis
    st.markdown(f'<div class="section-header">Analysis for {ticker}</div>', unsafe_allow_html=True)
    
    # Fetch risk analysis
    risk_data = fetch_api_data(f"/risk/{ticker}", {"days": time_range})
    
    if not risk_data:
        st.error(f"Failed to fetch data for {ticker}")
        return
    
    # Key Metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        sentiment_score = risk_data.get('sentiment_score', 0)
        st.markdown(f"""
        <div class="metric-card">
            <p class="metric-label">Sentiment Score</p>
            <p class="metric-value">{format_sentiment_score(sentiment_score)}</p>
            <p style="font-size: 0.8rem; color: #a0aec0; margin: 0;">Range: -1.0 to +1.0</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        sri = risk_data.get('sri', 0)
        risk_level = risk_data.get('risk_level', 'low')
        risk_color = get_risk_color(risk_level)
        st.markdown(f"""
        <div class="metric-card">
            <p class="metric-label">Sentiment Risk Index</p>
            <p class="metric-value" style="color: {risk_color};">{sri:.3f}</p>
            <p style="font-size: 0.8rem; color: #a0aec0; margin: 0;">Risk: {risk_level.upper()}</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        news_count = risk_data.get('news_count', 0)
        st.markdown(f"""
        <div class="metric-card">
            <p class="metric-label">News Articles</p>
            <p class="metric-value" style="color: #4299e1;">{news_count}</p>
            <p style="font-size: 0.8rem; color: #a0aec0; margin: 0;">Last {time_range} days</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        volatility = risk_data.get('volatility', 0)
        st.markdown(f"""
        <div class="metric-card">
            <p class="metric-label">Volatility</p>
            <p class="metric-value" style="color: #f6ad55;">{volatility:.2%}</p>
            <p style="font-size: 0.8rem; color: #a0aec0; margin: 0;">Price volatility</p>
        </div>
        """, unsafe_allow_html=True)
    
    # SRI Gauge
    st.markdown("---")
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.plotly_chart(create_sri_gauge(sri), use_container_width=True)
    
    with col2:
        st.markdown("""
        <div style="background: linear-gradient(135deg, #1a202c 0%, #2d3748 100%); 
                    border: 1px solid #4a5568; border-radius: 12px; padding: 1.5rem; margin: 1rem 0;">
            <h4 style="color: #fafafa; margin: 0 0 1rem 0;">Risk Level Guide</h4>
            <div style="margin: 0.5rem 0;">
                <span style="color: #68d391; font-weight: bold;">LOW (0.0-0.3):</span>
                <span style="color: #a0aec0;">Stable sentiment</span>
            </div>
            <div style="margin: 0.5rem 0;">
                <span style="color: #f6ad55; font-weight: bold;">MEDIUM (0.3-0.7):</span>
                <span style="color: #a0aec0;">Moderate risk</span>
            </div>
            <div style="margin: 0.5rem 0;">
                <span style="color: #fc8181; font-weight: bold;">HIGH (0.7-1.0):</span>
                <span style="color: #a0aec0;">High risk</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    # Recent News
    st.markdown("---")
    news_data = fetch_api_data(f"/news/{ticker}", {"days": time_range})
    
    if news_data and news_data.get('articles'):
        st.markdown('<div class="section-header">Recent News</div>', unsafe_allow_html=True)
        
        for article in news_data['articles'][:5]:  # Show top 5 articles
            title = article.get('title', 'No title')
            source = article.get('source', 'Unknown source')
            published_at = article.get('published_at', '')
            url = article.get('url', '#')
            
            # Format date
            if published_at:
                try:
                    pub_date = datetime.fromisoformat(published_at.replace('Z', '+00:00'))
                    formatted_date = pub_date.strftime('%Y-%m-%d %H:%M')
                except:
                    formatted_date = published_at
            else:
                formatted_date = 'Unknown date'
            
            st.markdown(f"""
            <div style="background: linear-gradient(135deg, #1a202c 0%, #2d3748 100%); 
                        border: 1px solid #4a5568; border-radius: 12px; padding: 1rem; margin: 0.5rem 0;">
                <h4 style="color: #fafafa; margin: 0 0 0.5rem 0;">
                    <a href="{url}" target="_blank" style="color: #4299e1; text-decoration: none;">{title}</a>
                </h4>
                <div style="color: #a0aec0; font-size: 0.9rem;">
                    <strong>{source}</strong> • {formatted_date}
                </div>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.markdown('<div class="section-header">Recent News</div>', unsafe_allow_html=True)
        st.info(f"No news articles found for {ticker} in the last {time_range} days.")
    
    # Footer
    st.markdown("---")
    st.markdown(
        "<div style='text-align: center; color: #a0aec0; font-size: 0.9rem; margin-top: 2rem;'>"
        "Stock Risk Monitor • Real-time sentiment analysis and risk assessment"
        "</div>",
        unsafe_allow_html=True
    )

if __name__ == "__main__":
    main()
