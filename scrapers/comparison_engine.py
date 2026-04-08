"""
Product Comparison Engine
Compares products across different e-commerce sites
"""

import sys
import os
import pandas as pd

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data.storage import storage
from nlp.sentiment import SentimentAnalyzer
from forecast.forecasting import PriceForecaster
from nlp.summarizer import ReviewSummarizer


class ComparisonEngine:
    def __init__(self):
        self.sentiment_analyzer = SentimentAnalyzer()
        self.price_forecaster = PriceForecaster()
        self.review_summarizer = ReviewSummarizer()
    
    def compare_products(self, product_name):
        """
        Compare a product across different sites
        
        Args:
            product_name (str): Name of the product to compare
            
        Returns:
            dict: Comparison results including prices, ratings, sentiment, forecasts
        """
        # Get all products with matching name
        products_df = storage.get_products().reset_index()  # Get all products
        
        if products_df.empty:
            return None
        
        # Filter by product name (Exact match preferred for accuracy)
        # normalize for comparison
        products_df['name_lower'] = products_df['product_name'].astype(str).str.lower().str.strip()
        target_name = product_name.lower().strip()
        
        matching_products = products_df[products_df['name_lower'] == target_name]
        
        # Fallback to contains if exact match fails (e.g. if user typed manually)
        if matching_products.empty:
             matching_products = products_df[products_df['name_lower'].str.contains(target_name, na=False)]
        
        if matching_products.empty:
            return None
        
        comparison_results = {
            'product_name': product_name,
            'sites': {},
            'best_price': None,
            'best_sentiment': None,
            'overall_recommendation': None
        }
        
        min_price = float('inf')
        max_sentiment = 0
        best_price_site = None
        best_sentiment_site = None
        
        # Compare each site
        for idx, row in matching_products.iterrows():
            site = row['site']
            product_id = row['product_id']
            
            site_data = {
                'product_id': product_id,
                'title': row.get('title', 'N/A'),
                'current_price': row.get('current_price') if pd.notna(row.get('current_price')) else row.get('price'),
                'rating': row.get('rating'),
                'reviews_count': row.get('reviews_count'),
                'availability': row.get('availability'),
                'url': row.get('url')
            }
            
            # Get sentiment analysis
            sentiment_summary = self.sentiment_analyzer.get_sentiment_summary(product_id, site)
            if sentiment_summary:
                site_data['sentiment'] = sentiment_summary
                site_data['sentiment_score'] = sentiment_summary['avg_sentiment_score']
                
                if sentiment_summary['avg_sentiment_score'] > max_sentiment:
                    max_sentiment = sentiment_summary['avg_sentiment_score']
                    best_sentiment_site = site
            else:
                site_data['sentiment'] = None
                site_data['sentiment_score'] = 0
            
            # Get price forecast
            forecast_result = self.price_forecaster.forecast_product_price(product_id, site, forecast_days=30)
            if forecast_result:
                site_data['forecast'] = forecast_result
                site_data['forecasted_price'] = forecast_result['forecasted_next_price']
                site_data['price_recommendation'] = forecast_result['recommendation']
            else:
                site_data['forecast'] = None
                site_data['forecasted_price'] = None
                site_data['price_recommendation'] = None
            
            # Get review summary
            summary = self.review_summarizer.summarize_product_reviews(product_id, site)
            site_data['review_summary'] = summary
            
            # Track best price
            if site_data['current_price'] and site_data['current_price'] < min_price:
                min_price = site_data['current_price']
                best_price_site = site
            
            comparison_results['sites'][site] = site_data
        
        # Determine best recommendations
        comparison_results['best_price'] = best_price_site
        comparison_results['best_sentiment'] = best_sentiment_site
        
        # Overall recommendation
        recommendations = []
        
        if best_price_site:
            price_diff_pct = ((min_price - comparison_results['sites'][best_price_site]['current_price']) / comparison_results['sites'][best_price_site]['current_price'] * 100) if comparison_results['sites'][best_price_site]['current_price'] > 0 else 0
            if price_diff_pct < -5:
                recommendations.append(f"💰 Best Price: {best_price_site.upper()} (Saves {abs(price_diff_pct):.1f}%)")
        
        if best_sentiment_site:
            recommendations.append(f"⭐ Best Reviews: {best_sentiment_site.upper()} (Avg Sentiment: {max_sentiment:.2f})")
        
        # Compare forecasts
        if len(comparison_results['sites']) > 1:
            for site, data in comparison_results['sites'].items():
                if data.get('forecast') and data['forecast'].get('recommendation'):
                    recommendations.append(f"📊 {site.upper()}: {data['forecast']['recommendation']}")
        
        comparison_results['overall_recommendation'] = recommendations
        
        return comparison_results
    
    def get_comparison_summary(self, product_name):
        """
        Get a text summary of product comparison
        
        Args:
            product_name (str): Product name
            
        Returns:
            str: Text summary
        """
        comparison = self.compare_products(product_name)
        
        if not comparison:
            return f"No products found for '{product_name}'"
        
        summary_lines = [f"📊 Comparison Results for: {product_name}", "=" * 50]
        
        for site, data in comparison['sites'].items():
            summary_lines.append(f"\n🏪 {site.upper()}:")
            summary_lines.append(f"  Price: ₹{data.get('current_price', 'N/A')}")
            summary_lines.append(f"  Rating: {data.get('rating', 'N/A')}")
            
            if data.get('sentiment'):
                sentiment = data['sentiment']
                summary_lines.append(f"  Sentiment: {sentiment['positive_pct']:.1f}% positive")
            
            if data.get('forecast'):
                forecast = data['forecast']
                summary_lines.append(f"  {forecast.get('recommendation', 'N/A')}")
        
        summary_lines.append("\n📋 Recommendations:")
        for rec in comparison.get('overall_recommendation', []):
            summary_lines.append(f"  • {rec}")
        
        return '\n'.join(summary_lines)


# Test function
if __name__ == "__main__":
    engine = ComparisonEngine()
    
    # Test comparison
    product_name = input("Enter product name to compare: ")
    summary = engine.get_comparison_summary(product_name)
    print(summary)

