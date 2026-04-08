"""
Review Summarization Module
Summarizes product reviews into concise bullet points
"""

import sys
import os
from collections import Counter
import re

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data.storage import storage


class ReviewSummarizer:
    def __init__(self):
        # Common positive and negative keywords
        self.positive_keywords = [
            'excellent', 'amazing', 'great', 'good', 'wonderful', 'best', 
            'perfect', 'love', 'recommend', 'satisfied', 'quality', 'fast',
            'value', 'comfortable', 'durable', 'easy', 'stylish'
        ]
        self.negative_keywords = [
            'bad', 'worst', 'poor', 'terrible', 'disappointed', 'don\'t buy',
            'waste', 'cheap', 'broken', 'damaged', 'slow', 'problem',
            'issue', 'defective', 'return', 'refund', 'uncomfortable'
        ]
    
    def clean_text(self, text):
        """Clean and normalize text"""
        # Convert to lowercase
        text = text.lower()
        
        # Remove URLs and special characters
        text = re.sub(r'http\S+|www\S+', '', text)
        text = re.sub(r'[^\w\s]', ' ', text)
        
        # Remove extra whitespace
        text = ' '.join(text.split())
        
        return text
    
    def extract_key_phrases(self, text, n=5):
        """
        Extract key phrases from text based on keyword frequency
        
        Args:
            text (str): Input text
            n (int): Number of key phrases to extract
            
        Returns:
            list: List of key phrases
        """
        # Clean text
        cleaned = self.clean_text(text)
        words = cleaned.split()
        
        # Get all keywords (positive + negative)
        all_keywords = self.positive_keywords + self.negative_keywords
        
        # Find keyword occurrences
        key_phrases = []
        for i, word in enumerate(words):
            if word in all_keywords:
                # Get context (2 words before and after)
                start = max(0, i - 2)
                end = min(len(words), i + 3)
                phrase = ' '.join(words[start:end])
                key_phrases.append(phrase)
        
        # Return most common phrases
        phrase_counts = Counter(key_phrases)
        return [phrase for phrase, _ in phrase_counts.most_common(n)]
    
    def summarize_reviews(self, reviews_text, max_summary_length=200):
        """
        Summarize multiple reviews into a concise summary
        
        Args:
            reviews_text (list): List of review texts
            max_summary_length (int): Maximum characters in summary
            
        Returns:
            str: Summary text
        """
        if not reviews_text:
            return "No reviews available."
        
        # Combine all reviews
        combined_text = ' '.join(reviews_text)
        
        # Extract key phrases
        key_phrases = self.extract_key_phrases(combined_text, n=10)
        
        # Count positive vs negative sentiment words
        positive_count = sum(1 for word in self.positive_keywords if word in combined_text.lower())
        negative_count = sum(1 for word in self.negative_keywords if word in combined_text.lower())
        
        # Build summary
        summary_parts = []
        
        # Overall sentiment
        if positive_count > negative_count:
            summary_parts.append("✓ Generally positive feedback from customers")
        elif negative_count > positive_count:
            summary_parts.append("⚠ Mixed to negative feedback from customers")
        else:
            summary_parts.append("➡ Mixed customer feedback")
        
        # Key points
        if key_phrases:
            summary_parts.append("\nKey points mentioned:")
            for i, phrase in enumerate(key_phrases[:5], 1):
                summary_parts.append(f"  {i}. {phrase.capitalize()}")
        
        # Add stats
        summary_parts.append(f"\nBased on {len(reviews_text)} review(s)")
        
        summary = '\n'.join(summary_parts)
        
        # Truncate if too long
        if len(summary) > max_summary_length:
            summary = summary[:max_summary_length] + "..."
        
        return summary
    
    def summarize_product_reviews(self, product_id, site=None):
        """
        Summarize reviews for a specific product
        
        Args:
            product_id (str): Product identifier
            site (str): Website name (optional)
            
        Returns:
            str: Summary text
        """
        reviews_df = storage.get_reviews(product_id, site)
        
        if reviews_df.empty:
            return "No reviews available for this product."
        
        # Get review texts
        reviews_text = reviews_df['review_text'].tolist()
        
        # Generate summary
        summary = self.summarize_reviews(reviews_text)
        
        return summary
    
    def generate_bullet_points(self, product_id, site=None, n=5):
        """
        Generate bullet point summary of reviews
        
        Args:
            product_id (str): Product identifier
            site (str): Website name (optional)
            n (int): Number of bullet points
            
        Returns:
            list: List of bullet point strings
        """
        reviews_df = storage.get_reviews(product_id, site)
        
        if reviews_df.empty:
            return ["No reviews available"]
        
        # Get review texts
        reviews_text = reviews_df['review_text'].tolist()
        
        # Extract key phrases
        combined_text = ' '.join(reviews_text)
        key_phrases = self.extract_key_phrases(combined_text, n=n*2)
        
        # Get most common phrases
        phrase_counts = Counter(key_phrases)
        top_phrases = [phrase for phrase, _ in phrase_counts.most_common(n)]
        
        return top_phrases
    
    def generate_bullet_points_from_reviews(self, reviews_text):
        """Generate bullet points from a list of review texts"""
        combined_text = ' '.join(reviews_text)
        return self.extract_key_phrases(combined_text, n=5)


# Test function
if __name__ == "__main__":
    summarizer = ReviewSummarizer()
    
    # Test with sample reviews
    test_reviews = [
        "Excellent product! Great build quality and fast delivery. Highly recommend.",
        "Good value for money. Satisfied with the purchase.",
        "Product quality is decent but customer service could be better.",
        "Not worth the price. Stopped working after a few days.",
        "Amazing quality, best purchase I've made. Love it!"
    ]
    
    print("Review Summarization Test:\n")
    summary = summarizer.summarize_reviews(test_reviews)
    print(summary)
    print("\nBullet Points:")
    bullets = summarizer.generate_bullet_points_from_reviews(test_reviews)
    for i, bullet in enumerate(bullets, 1):
        print(f"{i}. {bullet}")

