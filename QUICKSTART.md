# 🚀 ShopSage Quick Start Guide

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Download NLTK data
python -c "import nltk; nltk.download('punkt'); nltk.download('stopwords')"
```

## Running the Dashboard

```bash
streamlit run dashboard/app.py
```

The dashboard will open at `http://localhost:8501`

## Quick Test

### 1. Test Scrapers

```bash
# Test Amazon scraper
python scrapers/amazon.py

# Test Flipkart scraper
python scrapers/flipkart.py

# Test main scraper
python scrapers/main_scraper.py
```

### 2. Test NLP Modules

```bash
# Test sentiment analysis
python nlp/sentiment.py

# Test summarization
python nlp/summarizer.py
```

### 3. Test Forecasting

```bash
python forecast/forecasting.py
```

## Usage Example

### Search for a product:

1. Open the Streamlit dashboard
2. Navigate to "Search Product"
3. Enter product name (e.g., "iPhone 14")
4. Click "Search"
5. View results from Amazon and Flipkart

### Compare products:

1. Navigate to "Compare Products"
2. Enter product name
3. Click "Compare"
4. View price, rating, and sentiment comparison

### View analytics:

1. Navigate to "View Dashboard"
2. Select a product
3. Explore tabs:
   - **Overview**: Basic product info
   - **Sentiment**: Review sentiment analysis
   - **Price Trend**: Historical price chart
   - **Forecast**: Future price prediction

## Project Structure Quick Reference

```
scrapers/    # Web scraping (Amazon, Flipkart)
nlp/         # Sentiment & Summarization
forecast/    # Price forecasting
dashboard/   # Streamlit UI
data/        # CSV data storage
```

## Common Issues

### Issue: Module not found
**Solution**: Run from project root directory

### Issue: WebDriver error
**Solution**: Chrome browser must be installed

### Issue: NLTK data missing
**Solution**: Run `python -c "import nltk; nltk.download('punkt'); nltk.download('stopwords')"`

### Issue: Prophet not working
**Solution**: Simple forecasting will be used as fallback

## Next Steps

1. Search for a product
2. Scrape reviews
3. Analyze sentiment
4. View price forecasts
5. Compare products
6. Make informed purchase decisions!

---

Happy Shopping with ShopSage! 🛍️

