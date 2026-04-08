"""
Data Storage Module - Handles CSV operations for products, prices, and reviews
"""

import pandas as pd
import os
from datetime import datetime


class DataStorage:
    def __init__(self, data_dir='data'):
        self.data_dir = data_dir
        self.products_file = os.path.join(data_dir, 'products.csv')
        self.price_history_file = os.path.join(data_dir, 'price_history.csv')
        self.reviews_file = os.path.join(data_dir, 'reviews.csv')
        self.cleaned_reviews_file = os.path.join(data_dir, 'cleaned_reviews.csv')
        self.sentiment_file = os.path.join(data_dir, 'sentiment.csv')
        
        # Initialize CSV files if they don't exist
        self._initialize_files()
    
    def _initialize_files(self):
        """Initialize CSV files with headers if they don't exist"""
        os.makedirs(self.data_dir, exist_ok=True)
        
        # Initialize products.csv
        if not os.path.exists(self.products_file):
            products_df = pd.DataFrame(columns=['product_id', 'product_name', 'site', 
                                                'url', 'title', 'price', 
                                                'rating', 'reviews_count', 'availability', 
                                                'created_at', 'updated_at'])
            products_df.to_csv(self.products_file, index=False)
        
        # Initialize price_history.csv
        if not os.path.exists(self.price_history_file):
            price_df = pd.DataFrame(columns=['product_id', 'site', 'price', 'date'])
            price_df.to_csv(self.price_history_file, index=False)
        
        # Initialize reviews.csv
        if not os.path.exists(self.reviews_file):
            reviews_df = pd.DataFrame(columns=['product_id', 'site', 'review_text', 
                                              'rating', 'reviewer_name', 'date'])
            reviews_df.to_csv(self.reviews_file, index=False)
        
        # Initialize sentiment.csv
        if not os.path.exists(self.sentiment_file):
            sentiment_df = pd.DataFrame(columns=['product_id', 'site', 'review_text',
                                                 'sentiment_score', 'sentiment_label'])
            sentiment_df.to_csv(self.sentiment_file, index=False)
    
    def save_product(self, product_data):
        """
        Save or update product information
        
        Args:
            product_data (dict): Product information including product_id, product_name,
                                site, url, title, current_price, rating, etc.
        """
        try:
            # Ensure file exists
            if not os.path.exists(self.products_file):
                self._initialize_files()
            
            df = pd.read_csv(self.products_file)
            product_id = product_data.get('product_id')
            site = product_data.get('site')
            url = product_data.get('url')
            name = product_data.get('product_name')
            
            # Map price to appropriate column if needed
            if 'price' in product_data:
                product_data['price'] = product_data['price']
            elif 'current_price' in product_data:
                product_data['price'] = product_data['current_price']
                del product_data['current_price']
            
            # Check if product already exists
            existing = df[(df['product_id'] == product_id) & (df['site'] == site)]
            if existing.empty and url:
                existing = df[(df['url'] == url) & (df['site'] == site)]
            if existing.empty and name:
                existing = df[(df['product_name'] == name) & (df['site'] == site)]
            
            if not existing.empty:
                # Update existing product
                idx = existing.index
                existing_pid = existing.iloc[0].get('product_id')
                if (pd.isna(existing_pid) or str(existing_pid).strip() == '') and product_id:
                    df.loc[idx, 'product_id'] = product_id
                for key, value in product_data.items():
                    if key in df.columns:
                        df.loc[idx, key] = value
                df.loc[idx, 'updated_at'] = datetime.now().isoformat()
            else:
                # Add new product
                product_data['created_at'] = datetime.now().isoformat()
                product_data['updated_at'] = datetime.now().isoformat()
                df = pd.concat([df, pd.DataFrame([product_data])], ignore_index=True)
            
            df.to_csv(self.products_file, index=False)
        except Exception as e:
            print(f"[ERROR] Failed to save product: {str(e)}")
            # Try to create a new file
            try:
                self._initialize_files()
                pd.DataFrame([product_data]).to_csv(self.products_file, index=False)
            except Exception as e2:
                print(f"[ERROR] Failed to create new products file: {str(e2)}")
    
    def save_price_history(self, product_id, site, price):
        """
        Save price history entry
        
        Args:
            product_id (str): Unique product identifier
            site (str): Website (amazon/flipkart)
            price (float): Current price
        """
        df = pd.read_csv(self.price_history_file)
        new_entry = {
            'product_id': product_id,
            'site': site,
            'price': price,
            'date': datetime.now().strftime('%Y-%m-%d')
        }
        df = pd.concat([df, pd.DataFrame([new_entry])], ignore_index=True)
        df.to_csv(self.price_history_file, index=False)
    
    def save_review(self, review_data):
        """
        Save review data
        
        Args:
            review_data (dict): Review information including product_id, site,
                               review_text, rating, etc.
        """
        df = pd.read_csv(self.reviews_file)
        # Ensure stable dtypes to avoid FutureWarning when assigning strings into float columns
        try:
            for col in ['product_id', 'site', 'review_text', 'reviewer_name', 'date']:
                if col in df.columns:
                    df[col] = df[col].astype('object')
            if 'rating' in df.columns:
                df['rating'] = pd.to_numeric(df['rating'], errors='coerce')
        except Exception:
            pass
        try:
            pid = str(review_data.get('product_id', ''))
            site = str(review_data.get('site', ''))
            text = str(review_data.get('review_text', '')).strip()
            if not text:
                return
            mask = (df['product_id'].astype(str) == pid) & \
                   (df['site'].astype(str) == site) & \
                   (df['review_text'].astype(str).str.strip() == text)
            if mask.any():
                if 'rating' in review_data:
                    df.loc[mask, 'rating'] = pd.to_numeric(review_data.get('rating'), errors='coerce')
                if 'reviewer_name' in review_data:
                    new_name = review_data.get('reviewer_name')
                    if new_name is None:
                        new_name = ''
                    df.loc[mask, 'reviewer_name'] = str(new_name)
                df.loc[mask, 'date'] = str(review_data.get('date') or datetime.now().isoformat())
            else:
                df = pd.concat([df, pd.DataFrame([review_data])], ignore_index=True)
        except Exception:
            df = pd.concat([df, pd.DataFrame([review_data])], ignore_index=True)
        try:
            df['review_text_norm'] = df['review_text'].astype(str).str.strip()
            df = df.drop_duplicates(subset=['product_id', 'site', 'review_text_norm'], keep='last')
            df = df.drop(columns=['review_text_norm'])
        except Exception:
            pass
        df.to_csv(self.reviews_file, index=False)
    
    def save_sentiment(self, sentiment_data):
        """
        Save sentiment analysis results
        
        Args:
            sentiment_data (dict): Sentiment information including product_id, site,
                                  sentiment_score, sentiment_label
        """
        df = pd.read_csv(self.sentiment_file)
        df = pd.concat([df, pd.DataFrame([sentiment_data])], ignore_index=True)
        df.to_csv(self.sentiment_file, index=False)
    
    def get_products(self):
        """Get all products as a DataFrame"""
        try:
            if os.path.exists(self.products_file):
                return pd.read_csv(self.products_file)
            return pd.DataFrame()
        except Exception:
            return pd.DataFrame()
    
    def get_product(self, product_id, site=None):
        """Get product information"""
        df = pd.read_csv(self.products_file)
        if site:
            return df[(df['product_id'] == product_id) & (df['site'] == site)]
        return df[df['product_id'] == product_id]
    
    def get_price_history(self, product_id, site=None, days=30):
        """Get price history for a product"""
        df = pd.read_csv(self.price_history_file)
        df['date'] = pd.to_datetime(df['date'])
        
        filtered = df[df['product_id'] == product_id]
        if site:
            filtered = filtered[filtered['site'] == site]
        
        # Filter by date range
        if days:
            cutoff_date = datetime.now().date() - pd.Timedelta(days=days)
            filtered = filtered[filtered['date'].dt.date >= cutoff_date]
        
        return filtered.sort_values('date')
    
    def get_reviews(self, product_id, site=None):
        """Get reviews for a product, preferring cleaned reviews if available"""
        # Try to get from cleaned reviews first
        if os.path.exists(self.cleaned_reviews_file):
            try:
                cleaned_df = pd.read_csv(self.cleaned_reviews_file)
                if not cleaned_df.empty and 'product_id' in cleaned_df.columns:
                    # Ensure string comparison
                    cleaned_df['product_id'] = cleaned_df['product_id'].astype(str)
                    target_pid = str(product_id)
                    
                    filtered_cleaned = cleaned_df[cleaned_df['product_id'] == target_pid]
                    if site:
                        filtered_cleaned = filtered_cleaned[filtered_cleaned['site'] == site]
                    
                    if not filtered_cleaned.empty:
                        return filtered_cleaned
            except Exception as e:
                print(f"[WARN] Failed to read cleaned reviews: {e}")

        # Fallback to raw reviews
        if not os.path.exists(self.reviews_file):
            return pd.DataFrame()
            
        df = pd.read_csv(self.reviews_file)
        if df.empty or 'product_id' not in df.columns:
            return pd.DataFrame()
            
        # Ensure string comparison
        df['product_id'] = df['product_id'].astype(str)
        target_pid = str(product_id)
        
        filtered = df[df['product_id'] == target_pid]
        if site:
            filtered = filtered[filtered['site'] == site]
        return filtered
    
    def get_sentiment(self, product_id, site=None):
        """Get sentiment analysis results"""
        df = pd.read_csv(self.sentiment_file)
        filtered = df[df['product_id'] == product_id]
        if site:
            filtered = filtered[filtered['site'] == site]
        return filtered
    
    def product_exists(self, product_id, site):
        """Check if product exists in database"""
        df = pd.read_csv(self.products_file)
        return not df[(df['product_id'] == product_id) & (df['site'] == site)].empty
    
    def purge_demo_reviews(self):
        """Remove demo/fake reviews from reviews.csv"""
        try:
            if not os.path.exists(self.reviews_file):
                return
            df = pd.read_csv(self.reviews_file)
            if df.empty:
                return
            mask_demo_id = df['product_id'].astype(str).str.contains('demo', case=False, na=False)
            mask_demo_name = df['reviewer_name'].astype(str).str.match(r'Customer\d+', na=False)
            cleaned = df[~(mask_demo_id | mask_demo_name)]
            cleaned.to_csv(self.reviews_file, index=False)
        except Exception as e:
            print(f"[WARN] purge_demo_reviews failed: {str(e)}")


# Singleton instance
storage = DataStorage()
