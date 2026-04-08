# 🛍️ ShopSage - Intelligent E-Commerce Buyer Assistant

ShopSage is a data-driven dashboard application designed to help users make smarter buying decisions on e-commerce platforms like Amazon and Flipkart. It combines real-time price scraping, historical price tracking, price prediction, sentiment analysis, and review summarization.

## 🌟 Features

- **🔍 Multi-Site Search**: Search products across Amazon and Flipkart
- **📊 Price Tracking**: Historical price tracking with CSV storage
- **🤖 Price Prediction**: ML-powered price forecasting using Prophet/ARIMA
- **💬 Sentiment Analysis**: Analyze customer reviews (positive/negative/neutral)
- **📝 Review Summarization**: Generate concise summaries from multiple reviews
- **🆚 Product Comparison**: Compare same product across different sites
- **📈 Interactive Dashboard**: Beautiful Streamlit-based dashboard with charts

## 📋 Project Structure

```
ShopSage/
├── scrapers/           # Web scraping modules
│   ├── amazon.py      # Amazon scraper
│   ├── flipkart.py    # Flipkart scraper
│   ├── main_scraper.py    # Orchestrator
│   └── comparison_engine.py  # Comparison logic
├── nlp/               # Natural Language Processing
│   ├── sentiment.py   # Sentiment analysis
│   └── summarizer.py  # Review summarization
├── forecast/          # Price forecasting
│   └── forecasting.py # Prophet/ARIMA forecasting
├── dashboard/         # Streamlit dashboard
│   └── app.py        # Main dashboard application
├── data/              # Data storage
│   └── storage.py    # CSV data handlers
├── requirements.txt   # Python dependencies
└── README.md         # This file
```

## 🚀 Installation

### Prerequisites

- Python 3.8 or higher
- Chrome browser (for Selenium)
- pip package manager

### Setup Steps

1. **Clone or download the project**
```bash
cd ShopSage
```

2. **Create a virtual environment (recommended)**
```bash
python -m venv venv
# On Windows
venv\Scripts\activate
# On Linux/Mac
source venv/bin/activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Download NLTK data (if needed)**
```bash
python -c "import nltk; nltk.download('punkt'); nltk.download('stopwords')"
```

## 🎯 Usage

### Running the Dashboard

1. **Start the Streamlit dashboard**
```bash
streamlit run dashboard/app.py
```

2. **Access the dashboard** at `http://localhost:8501`

### Using the Dashboard

#### 1. Search Product
- Navigate to "Search Product" page
- Enter a product name (e.g., "iPhone 14")
- Click "Search" to find products on Amazon and Flipkart
- Optional: Enable "Scrape Reviews" to get customer reviews

#### 2. Compare Products
- Go to "Compare Products" page
- Enter a product name
- Click "Compare" to see price, rating, and review comparisons
- Get recommendations on which site to buy from

#### 3. View Dashboard
- Navigate to "View Dashboard"
- Select a product from the dropdown
- Explore tabs:
  - **Overview**: Product details and basic info
  - **Sentiment**: Sentiment analysis of reviews
  - **Price Trend**: Historical price charts
  - **Forecast**: Price predictions for next 30 days

### Command Line Usage

You can also use the modules independently:

```python
# Search products
from scrapers.main_scraper import MainScraper

scraper = MainScraper()
results = scraper.search_all_sites("iPhone 14")
print(results)
scraper.close()

# Analyze sentiment
from nlp.sentiment import SentimentAnalyzer

analyzer = SentimentAnalyzer()
result = analyzer.analyze("Great product! Love it!")
print(result)

# Forecast prices
from forecast.forecasting import PriceForecaster

forecaster = PriceForecaster()
forecast = forecaster.forecast_product_price("product_id", "amazon")
print(forecast)
```

## 📊 Data Storage

All data is stored in CSV files in the `data/` directory:

- `products.csv`: Master product list
- `price_history.csv`: Historical price data
- `reviews.csv`: Customer reviews
- `sentiment.csv`: Sentiment analysis results

## 🔧 Module Details

### 1. Scrapers Module (`scrapers/`)

- **amazon.py**: Scrapes Amazon India products
- **flipkart.py**: Scrapes Flipkart products
- **main_scraper.py**: Orchestrates scraping across sites
- **comparison_engine.py**: Compares products across sites

**Features**:
- Price extraction
- Rating and reviews count
- Review text extraction
- Product availability check

### 2. NLP Module (`nlp/`)

- **sentiment.py**: Sentiment analysis using TextBlob and VADER
- **summarizer.py**: Review summarization using keyword extraction

**Features**:
- Positive/Negative/Neutral classification
- Sentiment score calculation
- Key phrase extraction
- Review summarization

### 3. Forecast Module (`forecast/`)

- **forecasting.py**: Price prediction using ML models

**Features**:
- Prophet-based forecasting (advanced)
- Simple moving average forecasting (fallback)
- 30-day price predictions
- Buy/wait recommendations

### 4. Dashboard (`dashboard/`)

- **app.py**: Main Streamlit application

**Pages**:
- **Home**: Overview and instructions
- **Search Product**: Product search and scraping
- **Compare Products**: Multi-site comparison
- **View Dashboard**: Detailed product analysis
- **History**: Search history and data export

## 🎨 Dashboard Features

### Pages Overview

1. **Home**: Welcome page with project overview
2. **Search Product**: Real-time product search
3. **Compare Products**: Side-by-side comparison
4. **View Dashboard**: Detailed analytics with:
   - Product overview with ratings
   - Sentiment distribution charts
   - Price history trend lines
   - Price forecast with confidence intervals
5. **History**: Complete search history with CSV download

### Visualizations

- Price comparison bar charts
- Sentiment pie charts
- Historical price line charts
- Forecasted prices with confidence intervals
- Interactive metrics and gauges

## 🛠️ Customization

### Adding New E-commerce Sites

To add a new site (e.g., Myntra):

1. Create `scrapers/myntra.py` following the same structure
2. Add scraper to `main_scraper.py`:
```python
from scrapers.myntra import MyntraScraper

self.myntra_scraper = MyntraScraper()
```

3. Add search logic in `search_all_sites()` method

### Adjusting Forecast Parameters

In `forecast/forecasting.py`, modify:
- `forecast_days`: Number of days to forecast
- Model parameters in Prophet initialization

### Changing Sentiment Thresholds

In `nlp/sentiment.py`, adjust:
- `polarity > 0.1` for positive
- `polarity < -0.1` for negative
- Otherwise neutral

## 🐛 Troubleshooting

### Selenium Errors

**Issue**: WebDriver not found
**Solution**: Install ChromeDriver automatically via `webdriver-manager` or manually download

### Import Errors

**Issue**: Module not found
**Solution**: Ensure you're running from project root and all `__init__.py` files exist

### Data Not Saving

**Issue**: CSV files not updating
**Solution**: Check file permissions in `data/` directory

### Memory Issues

**Issue**: Out of memory during scraping
**Solution**: Reduce `max_reviews` parameter or close scrapers properly

## 📝 Notes

- **Privacy**: All data is stored locally in CSV files
- **Rate Limiting**: Be respectful of e-commerce sites' terms of service
- **Accuracy**: Scraping may break if site HTML structure changes
- **Prophet**: Requires larger datasets for accurate forecasting (>7 data points)

## 🎓 Project Components

This is a comprehensive final-year project featuring:

1. **Web Scraping**: Selenium-based data extraction
2. **Data Storage**: CSV-based data management
3. **NLP**: Sentiment analysis and text summarization
4. **Time-Series Analysis**: Price forecasting with ML
5. **Data Visualization**: Interactive charts with Plotly
6. **Web Application**: Streamlit dashboard
7. **Product Comparison**: Multi-site analysis engine

## 📄 License

This project is for educational purposes as part of a final-year project.

## 👨‍💻 Author

Created as a final-year project for demonstrating:
- Full-stack application development
- Data science and machine learning
- Web scraping and automation
- NLP techniques
- Time-series forecasting
- Interactive data visualization

## 🙏 Acknowledgments

- BeautifulSoup for HTML parsing
- Selenium for browser automation
- TextBlob and VADER for sentiment analysis
- Prophet for time-series forecasting
- Streamlit for the dashboard framework
- Plotly for interactive visualizations

---

**Happy Shopping with ShopSage! 🛍️**

   streamlit run dashboard/app.py