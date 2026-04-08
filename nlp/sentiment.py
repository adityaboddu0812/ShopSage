"""
Sentiment Analysis Module
Analyzes product reviews to determine sentiment (positive/negative/neutral)
"""

import re
import sys
import os
from textblob import TextBlob
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import nltk

# Download required NLTK data
try:
    nltk.download('punkt', quiet=True)
    nltk.download('stopwords', quiet=True)
except:
    pass

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data.storage import storage


class SentimentAnalyzer:
    def __init__(self):
        self.vader_analyzer = SentimentIntensityAnalyzer()
    
    def clean_text(self, text):
        """Clean and preprocess text for sentiment analysis"""
        # Convert to lowercase
        text = text.lower()
        
        # Remove URLs
        text = re.sub(r'http\S+|www\S+', '', text)
        
        # Remove special characters but keep spaces
        text = re.sub(r'[^\w\s]', '', text)
        
        # Remove extra whitespace
        text = ' '.join(text.split())
        
        return text
    
    def analyze_with_textblob(self, text):
        """
        Analyze sentiment using TextBlob
        
        Returns:
            dict: Sentiment scores and label
        """
        cleaned_text = self.clean_text(text)
        blob = TextBlob(cleaned_text)
        polarity = blob.sentiment.polarity
        
        # Determine label
        if polarity > 0.1:
            label = 'positive'
        elif polarity < -0.1:
            label = 'negative'
        else:
            label = 'neutral'
        
        return {
            'score': polarity,
            'label': label,
            'method': 'textblob'
        }
    
    def analyze_with_vader(self, text):
        """
        Analyze sentiment using VADER
        
        Returns:
            dict: Sentiment scores and label
        """
        # VADER works better with original text (case-sensitive)
        scores = self.vader_analyzer.polarity_scores(text)
        compound = scores['compound']
        
        # Determine label
        if compound >= 0.05:
            label = 'positive'
        elif compound <= -0.05:
            label = 'negative'
        else:
            label = 'neutral'
        
        return {
            'score': compound,
            'label': label,
            'method': 'vader',
            'pos': scores['pos'],
            'neg': scores['neg'],
            'neu': scores['neu']
        }
    
    def analyze(self, text, method='hybrid'):
        """
        Analyze sentiment using specified method
        
        Args:
            text (str): Text to analyze
            method (str): 'textblob', 'vader', or 'hybrid'
            
        Returns:
            dict: Sentiment analysis results
        """
        if method == 'textblob':
            return self.analyze_with_textblob(text)
        elif method == 'vader':
            return self.analyze_with_vader(text)
        else:  # hybrid
            vader_result = self.analyze_with_vader(text)
            textblob_result = self.analyze_with_textblob(text)
            
            # Average the scores
            avg_score = (vader_result['score'] + textblob_result['score']) / 2
            
            # Use VADER's label as it's generally more accurate
            return {
                'score': avg_score,
                'label': vader_result['label'],
                'method': 'hybrid',
                'vader_score': vader_result['score'],
                'textblob_score': textblob_result['score']
            }
    
    def analyze_reviews_for_product(self, product_id, site=None):
        """
        Analyze all reviews for a product and save results
        
        Args:
            product_id (str): Product identifier
            site (str): Website name (optional)
        """
        # Get reviews
        reviews_df = storage.get_reviews(product_id, site)
        
        if reviews_df.empty:
            print(f"No reviews found for product {product_id}")
            return
        
        # Analyze each review
        for idx, row in reviews_df.iterrows():
            review_text = row['review_text']
            
            # Skip if review is too short
            if len(review_text.split()) < 3:
                continue
            
            # Analyze sentiment
            result = self.analyze(review_text, method='hybrid')
            
            # Save sentiment result
            sentiment_data = {
                'product_id': product_id,
                'site': row.get('site', ''),
                'review_text': review_text,
                'sentiment_score': result['score'],
                'sentiment_label': result['label']
            }
            
            storage.save_sentiment(sentiment_data)
        
        print(f"Analyzed {len(reviews_df)} reviews for product {product_id}")
    
    def get_sentiment_summary(self, product_id, site=None):
        """
        Get sentiment summary statistics for a product
        
        Args:
            product_id (str): Product identifier
            site (str): Website name (optional)
            
        Returns:
            dict: Sentiment statistics
        """
        sentiment_df = storage.get_sentiment(product_id, site)
        
        if sentiment_df.empty:
            return None
        
        total = len(sentiment_df)
        positive = len(sentiment_df[sentiment_df['sentiment_label'] == 'positive'])
        negative = len(sentiment_df[sentiment_df['sentiment_label'] == 'negative'])
        neutral = len(sentiment_df[sentiment_df['sentiment_label'] == 'neutral'])
        
        avg_score = sentiment_df['sentiment_score'].mean()
        
        return {
            'total_reviews': total,
            'positive': positive,
            'negative': negative,
            'neutral': neutral,
            'positive_pct': (positive / total * 100) if total > 0 else 0,
            'negative_pct': (negative / total * 100) if total > 0 else 0,
            'neutral_pct': (neutral / total * 100) if total > 0 else 0,
            'avg_sentiment_score': avg_score
        }


# Test function
if __name__ == "__main__":
    analyzer = SentimentAnalyzer()
    
    # Test with sample reviews
    test_reviews = [
        "Amazing product! Very satisfied with my purchase.",
        "Terrible quality. Not worth the money at all.",
        "It's okay, nothing special.",
        "Excellent build quality and fast delivery.",
        "Poor customer service and product stopped working after a week."
    ]
    
    print("Sentiment Analysis Test:\n")
    for review in test_reviews:
        result = analyzer.analyze(review)
        print(f"Review: {review}")
        print(f"Sentiment: {result['label'].upper()} (Score: {result['score']:.3f})")
        print()

