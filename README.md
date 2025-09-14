# Stock Risk Monitor

A real-time stock sentiment analysis and risk monitoring system that analyzes news sentiment to provide market insights and stock recommendations.

## Features

- **Real-time News Analysis**: Fetches and analyzes news from multiple sources
- **Sentiment Scoring**: Uses VADER sentiment analysis for accurate sentiment detection
- **Stock Discovery**: Automatically identifies stocks mentioned in news articles
- **Risk Assessment**: Calculates Sentiment Risk Index (SRI) for each stock
- **Market Overview**: Provides real-time market sentiment across major indices
- **Interactive Dashboard**: Clean, dark-mode UI with real-time updates
- **API-First Design**: RESTful API for easy integration

## Architecture

- **Backend**: FastAPI with async support
- **Frontend**: Streamlit dashboard
- **News Sources**: NewsAPI, Finnhub, Yahoo Finance
- **Sentiment Analysis**: VADER sentiment analyzer
- **Caching**: In-memory caching for performance

## Quick Start

### Prerequisites

- Python 3.8+
- News API keys (optional but recommended)

### Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/stock-risk-monitor.git
cd stock-risk-monitor
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables:
```bash
cp env.example .env
# Edit .env with your API keys
```

4. Start the application:
```bash
# Option 1: Use the start script
python start.py

# Option 2: Start manually
# Terminal 1 - Backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload

# Terminal 2 - Frontend
python -m streamlit run ui/app.py --server.port 8501 --server.address 0.0.0.0
```

5. Access the application:
- Frontend: http://localhost:8501
- API Documentation: http://localhost:8001/docs
- API Health: http://localhost:8001/health

## Configuration

### Environment Variables

Create a `.env` file with the following variables:

```env
# News API Keys (Required for real-time analysis)
NEWSAPI_KEY=your_newsapi_key_here
FINNHUB_KEY=your_finnhub_key_here

# Optional: Database Configuration
DATABASE_URL=sqlite:///./stock_risk_monitor.db

# Optional: Redis Configuration for Caching
REDIS_URL=redis://localhost:6379

# Application Settings
DEBUG=True
LOG_LEVEL=INFO
```

### API Keys

1. **NewsAPI**: Get your free API key at [newsapi.org](https://newsapi.org/)
2. **Finnhub**: Get your free API key at [finnhub.io](https://finnhub.io/)

## API Endpoints

### Core Endpoints

- `GET /` - API status
- `GET /health` - Health check
- `GET /top-sentiment` - Get top bullish/bearish stocks
- `GET /risk/{ticker}` - Get risk analysis for a stock
- `GET /news/{ticker}` - Get news for a stock
- `GET /price/{ticker}` - Get price data for a stock

### Parameters

- `limit`: Number of results to return (default: 10)
- `hours`: Hours of news to analyze (default: 24)
- `days`: Days of data to fetch (default: 7)

## Usage

### Real-time Analysis

The system automatically:
1. Fetches recent market news from multiple sources
2. Extracts stock mentions from headlines and content
3. Analyzes sentiment using VADER
4. Ranks stocks by sentiment score
5. Updates the dashboard in real-time

### Manual Analysis

1. Enter a stock ticker in the sidebar
2. Select analysis period (1-30 days)
3. View sentiment score, risk level, and news articles
4. Use the refresh button to update data

## Development

### Project Structure

```
stock-risk-monitor/
├── app/
│   ├── main.py                 # FastAPI application
│   ├── models/
│   │   └── schemas.py          # Pydantic models
│   └── services/
│       ├── news_service.py     # News fetching
│       ├── market_service.py   # Market data
│       ├── sentiment_service_simple.py  # Sentiment analysis
│       ├── risk_service.py     # Risk calculation
│       ├── cache_service.py    # Caching
│       └── market_news_service.py  # Market news analysis
├── ui/
│   └── app.py                  # Streamlit dashboard
├── requirements.txt            # Dependencies
├── start.py                    # Startup script
└── README.md
```

### Adding New News Sources

1. Create a new method in `MarketNewsService`
2. Add the source to the `fetch_market_news` method
3. Update the `extract_stock_mentions` method if needed

### Customizing Sentiment Analysis

1. Modify `SimpleSentimentService` in `app/services/sentiment_service_simple.py`
2. Adjust sentiment thresholds in the UI
3. Add custom sentiment indicators

## Deployment

### Local Development

```bash
python start.py
```

### Production

1. Set up a production environment
2. Configure environment variables
3. Use a production WSGI server like Gunicorn
4. Set up reverse proxy with Nginx
5. Configure SSL certificates

### Docker (Optional)

```bash
# Build image
docker build -t stock-risk-monitor .

# Run container
docker run -p 8001:8001 -p 8501:8501 stock-risk-monitor
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Disclaimer

This tool is for educational and research purposes only. It should not be used as the sole basis for investment decisions. Always consult with a qualified financial advisor before making investment decisions.

## Support

For issues and questions:
1. Check the [Issues](https://github.com/yourusername/stock-risk-monitor/issues) page
2. Create a new issue with detailed information
3. Include logs and error messages

## Changelog

### v1.0.0
- Initial release
- Real-time news sentiment analysis
- Stock risk monitoring
- Interactive dashboard
- RESTful API