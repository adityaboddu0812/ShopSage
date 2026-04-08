"""
Price Forecasting Module
Forecasts future prices using time-series analysis
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys
import os

try:
    from prophet import Prophet
    PROPHET_AVAILABLE = True
except ImportError:
    PROPHET_AVAILABLE = False
    print("Warning: Prophet not available. Install with: pip install prophet")

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data.storage import storage


class PriceForecaster:
    def __init__(self):
        self.prophet_available = PROPHET_AVAILABLE
    
    def simple_forecast(self, price_history, forecast_days=30):
        """
        Simple moving average forecast
        
        Args:
            price_history (DataFrame): Historical price data
            forecast_days (int): Number of days to forecast
            
        Returns:
            DataFrame: Forecasted prices
        """
        if price_history.empty or len(price_history) < 2:
            return None
        
        # Calculate average price
        avg_price = price_history['price'].mean()
        last_price = price_history['price'].iloc[-1]
        
        # Simple linear trend
        prices = price_history['price'].values
        dates = pd.to_datetime(price_history['date'])
        
        # Calculate simple trend
        trend = (prices[-1] - prices[0]) / len(prices) if len(prices) > 1 else 0
        
        # Generate forecast dates
        last_date = dates.iloc[-1]
        forecast_dates = [last_date + timedelta(days=i+1) for i in range(forecast_days)]
        
        # Generate forecast prices
        forecast_prices = []
        for i, date in enumerate(forecast_dates):
            # Use average between last price and trend projection
            forecasted = last_price + (trend * (i + 1))
            # Don't let price go negative
            forecasted = max(forecasted, avg_price * 0.5)
            forecast_prices.append(forecasted)
        
        # Create forecast DataFrame
        forecast_df = pd.DataFrame({
            'date': forecast_dates,
            'forecast_price': forecast_prices,
            'actual_price': [None] * forecast_days
        })
        
        return forecast_df
    
    def prophet_forecast(self, price_history, forecast_days=30):
        """
        Forecast using Facebook Prophet
        
        Args:
            price_history (DataFrame): Historical price data
            forecast_days (int): Number of days to forecast
            
        Returns:
            DataFrame: Forecasted prices
        """
        if not self.prophet_available:
            return self.simple_forecast(price_history, forecast_days)
        
        if price_history.empty or len(price_history) < 7:
            return self.simple_forecast(price_history, forecast_days)
        
        try:
            # Prepare data for Prophet
            # Prophet expects 'ds' (datetime) and 'y' (value) columns
            prophet_data = price_history[['date', 'price']].copy()
            prophet_data.columns = ['ds', 'y']
            prophet_data['ds'] = pd.to_datetime(prophet_data['ds'])
            
            # Remove any NaN values
            prophet_data = prophet_data.dropna()
            
            if len(prophet_data) < 7:
                return self.simple_forecast(price_history, forecast_days)
            
            # Create and fit model
            model = Prophet(
                daily_seasonality=False,
                weekly_seasonality=True,
                yearly_seasonality=False,
                seasonality_mode='multiplicative'
            )
            model.fit(prophet_data)
            
            # Make future dataframe
            future = model.make_future_dataframe(periods=forecast_days)
            
            # Forecast
            forecast = model.predict(future)
            
            # Extract forecasted values
            forecast_only = forecast.tail(forecast_days)[['ds', 'yhat', 'yhat_lower', 'yhat_upper']]
            forecast_only.columns = ['date', 'forecast_price', 'lower_bound', 'upper_bound']
            
            return forecast_only
            
        except Exception as e:
            print(f"Prophet forecast error: {str(e)}")
            return self.simple_forecast(price_history, forecast_days)
    
    def forecast_product_price(self, product_id, site, forecast_days=30, method='prophet'):
        """
        Forecast prices for a specific product
        
        Args:
            product_id (str): Product identifier
            site (str): Website name
            forecast_days (int): Number of days to forecast
            method (str): 'prophet' or 'simple'
            
        Returns:
            dict: Forecast results and statistics
        """
        # Get price history
        price_history = storage.get_price_history(product_id, site, days=90)
        
        if price_history.empty:
            return None
        
        # Sort by date
        price_history = price_history.sort_values('date')
        
        # Forecast
        if method == 'prophet':
            forecast_df = self.prophet_forecast(price_history, forecast_days)
        else:
            forecast_df = self.simple_forecast(price_history, forecast_days)
        
        if forecast_df is None:
            return None
        
        # Calculate statistics
        current_price = price_history['price'].iloc[-1]
        avg_price = price_history['price'].mean()
        min_price = price_history['price'].min()
        max_price = price_history['price'].max()
        
        # Forecast statistics
        forecasted_next_price = forecast_df['forecast_price'].iloc[0] if not forecast_df.empty else current_price
        forecasted_avg_price = forecast_df['forecast_price'].mean()
        
        # Trend analysis
        price_change = forecasted_next_price - current_price
        price_change_pct = (price_change / current_price * 100) if current_price > 0 else 0
        
        # Determine recommendation
        if price_change_pct < -5:
            recommendation = "Wait - Price expected to drop"
            recommendation_color = "green"
        elif price_change_pct > 5:
            recommendation = "Buy now - Price expected to rise"
            recommendation_color = "red"
        else:
            recommendation = "Price expected to be stable"
            recommendation_color = "yellow"
        
        result = {
            'product_id': product_id,
            'site': site,
            'current_price': current_price,
            'avg_price': avg_price,
            'min_price': min_price,
            'max_price': max_price,
            'forecasted_next_price': forecasted_next_price,
            'forecasted_avg_price': forecasted_avg_price,
            'price_change': price_change,
            'price_change_pct': price_change_pct,
            'recommendation': recommendation,
            'recommendation_color': recommendation_color,
            'forecast_data': forecast_df,
            'historical_data': price_history
        }
        
        return result
    
    def compare_forecasts(self, product_name):
        """
        Compare price forecasts across different sites
        
        Args:
            product_name (str): Product name to compare
            
        Returns:
            dict: Comparison results
        """
        # Get all products with this name
        products_df = pd.read_csv('data/products.csv')
        matching_products = products_df[products_df['product_name'] == product_name]
        
        if matching_products.empty:
            return None
        
        results = {}
        
        for idx, row in matching_products.iterrows():
            product_id = row['product_id']
            site = row['site']
            
            forecast_result = self.forecast_product_price(product_id, site)
            
            if forecast_result:
                results[site] = {
                    'current_price': forecast_result['current_price'],
                    'forecasted_price': forecast_result['forecasted_next_price'],
                    'recommendation': forecast_result['recommendation'],
                    'forecast_data': forecast_result['forecast_data']
                }
        
        return results


# Test function
if __name__ == "__main__":
    forecaster = PriceForecaster()
    
    # Create sample price history for testing
    dates = pd.date_range(start='2024-01-01', end='2024-10-27', freq='D')
    prices = 1000 + np.random.randn(len(dates)).cumsum() * 10
    
    sample_history = pd.DataFrame({
        'date': dates,
        'price': prices,
        'product_id': 'test_product',
        'site': 'test_site'
    })
    
    print("Price Forecasting Test:\n")
    
    # Test simple forecast
    simple_forecast = forecaster.simple_forecast(sample_history, forecast_days=30)
    if simple_forecast is not None:
        print(f"Current price: ₹{sample_history['price'].iloc[-1]:.2f}")
        print(f"Forecasted price (30 days): ₹{simple_forecast['forecast_price'].iloc[-1]:.2f}")
    
    # Test Prophet forecast if available
    if forecaster.prophet_available:
        print("\nTesting Prophet forecast...")
        prophet_forecast = forecaster.prophet_forecast(sample_history, forecast_days=30)
        if prophet_forecast is not None:
            print(f"Prophet forecast price (30 days): ₹{prophet_forecast['forecast_price'].iloc[-1]:.2f}")

