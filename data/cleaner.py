import pandas as pd
import os
import re
from bs4 import BeautifulSoup

def clean_reviews(product_id):
    """
    Clean reviews for a specific product_id and save to cleaned_reviews.csv.
    
    Args:
        product_id (str): The product ID to clean reviews for.
    """
    base_dir = os.path.dirname(os.path.abspath(__file__))
    reviews_file = os.path.join(base_dir, 'reviews.csv')
    cleaned_file = os.path.join(base_dir, 'cleaned_reviews.csv')
    
    # 1. Read reviews.csv
    if not os.path.exists(reviews_file):
        print("reviews.csv not found.")
        return False
        
    try:
        df = pd.read_csv(reviews_file)
    except Exception as e:
        print(f"Error reading reviews.csv: {e}")
        return False
        
    if df.empty or 'product_id' not in df.columns:
        print("reviews.csv is empty or missing product_id column.")
        return False

    # 2. Filter rows where product_id == given product_id
    # Ensure types match for comparison
    df['product_id'] = df['product_id'].astype(str)
    product_id = str(product_id)
    
    product_reviews = df[df['product_id'] == product_id].copy()
    
    if product_reviews.empty:
        print(f"No reviews found for product_id: {product_id}")
        return False

    # 3. Clean review_text
    def clean_text(text):
        if not isinstance(text, str):
            return ""
            
        # Remove HTML tags
        soup = BeautifulSoup(text, "html.parser")
        text = soup.get_text()
        
        # Remove "READ MORE" text (common scraping artifact)
        text = text.replace("READ MORE", "").replace("Read more", "")
        
        # Remove extra spaces and newlines
        text = re.sub(r'\s+', ' ', text).strip()
        
        # Remove reviews that are likely just names (common scraping issue)
        # Strategy:
        # 1. If text matches the reviewer_name (if passed or available in context - here we don't have row context in map)
        #    Wait, we need row context. apply(clean_text) is on series.
        #    We should switch to iterating or using apply on DataFrame axis=1 to access reviewer_name.
        
        # 2. Heuristic: If short (< 5 words) AND contains NO common review keywords
        word_count = len(text.split())
        if word_count < 5:
            # Allow list - words that indicate a real review even if short
            safe_keywords = [
                "good", "bad", "nice", "best", "worst", "excellent", "poor", 
                "awesome", "great", "love", "hate", "worth", "waste", "money", 
                "quality", "product", "phone", "working", "works", "super", 
                "sound", "camera", "battery", "display", "screen", "fast", 
                "slow", "happy", "sad", "ok", "okay", "average", "decent", 
                "fine", "perfect", "value", "price", "buy", "buying", "bought",
                "issue", "problem", "return", "refund", "service", "delivery",
                "received", "recommend", "recommended", "satisfied", "disappointed"
            ]
            
            # Check if any safe keyword is in the text (case insensitive)
            text_lower = text.lower()
            has_safe_word = any(keyword in text_lower for keyword in safe_keywords)
            
            # Also keep if it contains "not" or "n't" (negation usually implies opinion)
            has_negation = "not" in text_lower or "n't" in text_lower
            
            if not (has_safe_word or has_negation):
                # If it's short and has no review-like words, it's likely a name or junk
                # e.g. "Sandesh Kumar Pattanayak" (3 words, no keywords) -> Removed
                # e.g. "Super sound quality" (3 words, 'super', 'sound', 'quality') -> Kept
                return None
            
            # If word count is extremely low (< 3) and we are here, strict check applied above
            # But we previously relaxed the limit to < 3. 
            # Now we apply strict keyword check for anything < 5.
            
            # Special case: very short reviews (< 3 words) MUST have a keyword to survive
            if word_count < 3 and not (has_safe_word or has_negation):
                return None

        junk_patterns = ["function()", "P.when", "execute(function", "{", "});"]
        for junk in junk_patterns:
            if junk in text:
                return None
        
        # Remove Flipkart specific footer junk
        footer_keywords = [
            "Flipkart Internet Private Limited",
            "ABOUTContact Us",
            "MyntraCleartripShopsy",
            "Mail Us:",
            "CIN : U51109KA",
            "Consumer Policy",
            "Help Center",
            "© 2007-",
        ]
        for keyword in footer_keywords:
            if keyword in text:
                return None

        # Remove titles that are mistakenly scraped as reviews
        # Check if text ends with "Reviews" and is short-ish (titles are usually not paragraphs)
        # OR if it contains "Reviews" and has brand names but no real sentiment text
        if text.strip().endswith("Reviews") and len(text) < 150:
            return None
                
        # Remove reviews with less than 3 words (redundant now but kept for safety)
        # We already handled strict keyword check for < 5 words above.
        # So we can remove this block or keep it as a hard floor for empty/1-char strings
        word_count = len(text.split())
        if word_count < 1:
            return None
            
        return text

    # Apply cleaning
    product_reviews['review_text'] = product_reviews['review_text'].apply(clean_text)
    
    # Drop rows where review_text became None (junk or short)
    product_reviews = product_reviews.dropna(subset=['review_text'])
    
    # Remove duplicate reviews
    product_reviews = product_reviews.drop_duplicates(subset=['review_text'])
    
    # Drop reviewer_name column if it exists (as per user request)
    if 'reviewer_name' in product_reviews.columns:
        product_reviews = product_reviews.drop(columns=['reviewer_name'])
    
    if product_reviews.empty:
        print(f"No valid reviews left after cleaning for product_id: {product_id}")
        return False

    # 4. Save to cleaned_reviews.csv with overwrite logic (replace old reviews for this product)
    try:
        if os.path.exists(cleaned_file):
            # Read existing cleaned file
            try:
                df_cleaned = pd.read_csv(cleaned_file)
                # Ensure product_id is string for comparison
                if 'product_id' in df_cleaned.columns:
                    df_cleaned['product_id'] = df_cleaned['product_id'].astype(str)
                
                # Remove old reviews for this product
                df_cleaned = df_cleaned[df_cleaned['product_id'] != product_id]
                
                # Append new reviews
                df_final = pd.concat([df_cleaned, product_reviews], ignore_index=True)
            except pd.errors.EmptyDataError:
                # If file exists but is empty
                df_final = product_reviews
        else:
            # Create new file
            df_final = product_reviews
            
        # Save back
        df_final.to_csv(cleaned_file, index=False)
        print(f"Successfully cleaned and saved {len(product_reviews)} reviews for {product_id} to {cleaned_file}")
        return True
    except Exception as e:
        print(f"Error saving to cleaned_reviews.csv: {e}")
        return False
