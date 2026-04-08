"""
Main Scraper Module - Orchestrates scraping from multiple e-commerce sites
"""

import sys
import os
from datetime import datetime
import hashlib

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.amazon import AmazonScraper
from scrapers.flipkart import FlipkartScraper
from data.storage import storage


class MainScraper:
    def __init__(self):
        self.amazon_scraper = AmazonScraper()
        self.flipkart_scraper = FlipkartScraper()
    
    def scrape_specific_product(self, url, site):
        """
        Scrape a specific product by URL
        
        Args:
            url (str): Product URL
            site (str): 'amazon' or 'flipkart'
            
        Returns:
            dict: Product information
        """
        try:
            print(f"[REAL-TIME] Scraping {site} URL: {url}")
            if site == 'amazon':
                info = self.amazon_scraper.scrape_product_details(url)
            elif site == 'flipkart':
                info = self.flipkart_scraper.scrape_product_details(url)
            else:
                print(f"[REAL-TIME] Unknown site: {site}")
                return None
                
            if info and info.get('title'):
                # Save to database immediately as requested
                # We need a product_id. If not in info, generate or use URL hash
                if 'product_id' not in info:
                    # Try to extract from storage if we can, but here we might need to rely on the caller or generate new
                    # For now, let's generate a consistent ID based on URL if not present
                    info['product_id'] = f"{site}_{hashlib.md5(url.encode()).hexdigest()[:16]}"
                
                # Ensure product name is set (might be missing if direct scrape)
                # if 'product_name' not in info:
                #      info['product_name'] = info['title'] # Fallback logic removed per requirement

                
                storage.save_product(info)
                if info.get('price'):
                    storage.save_price_history(info['product_id'], site, info['price'])
                
                print(f"[REAL-TIME] {site.upper()} SUCCESS: {info.get('title', 'N/A')[:50]}... - Price: ₹{info.get('price', 'N/A')}")
                
                try:
                    print(f"[REAL-TIME] Scraping {site} reviews (top 10)...")
                    reviews = self.scrape_reviews(url, site, max_reviews=10, product_id=info['product_id'])
                    print(f"[REAL-TIME] {site.upper()} reviews saved: {len(reviews)}")
                except Exception as e:
                    print(f"[REAL-TIME] {site.upper()} review scraping error: {str(e)}")
                
                return info
            else:
                print(f"[REAL-TIME] {site.upper()} returned no data")
                return None
                
        except Exception as e:
            print(f"[REAL-TIME] Error scraping {site}: {str(e)}")
            import traceback
            print(traceback.format_exc())
            return None

    def search_all_sites(self, product_name):
        """
        Search for a product across all supported sites
        
        Args:
            product_name (str): Name of the product to search
            
        Returns:
            dict: Product information from all sites
        """
        results = {}
        
        # Generate a unique product ID based on search query
        product_id_base = hashlib.md5(product_name.encode()).hexdigest()[:16]
        
        # Search Amazon
        print(f"[REAL-TIME] Searching Amazon for '{product_name}'...")
        try:
            amazon_info = self.amazon_scraper.search_product(product_name)
            print(f"[REAL-TIME] Amazon returned: {amazon_info}")
            if amazon_info and amazon_info.get('title'):
                product_id = f"amazon_{product_id_base}"
                results['amazon'] = {
                    'product_id': product_id,
                    'product_name': product_name,
                    'site': 'amazon',
                    'url': amazon_info.get('url'),
                    'title': amazon_info.get('title'),
                    'current_price': amazon_info.get('price'),
                    'rating': amazon_info.get('rating'),
                    'reviews_count': amazon_info.get('reviews_count'),
                    'availability': amazon_info.get('availability')
                }
                
                # Save to database
                storage.save_product(results['amazon'])
                if amazon_info.get('price'):
                    storage.save_price_history(product_id, 'amazon', amazon_info.get('price'))
                
                print(f"[REAL-TIME] Amazon SUCCESS: {amazon_info.get('title', 'N/A')[:50]}... - Price: ₹{amazon_info.get('price', 'N/A')}")
            else:
                print(f"[REAL-TIME] Amazon returned no data")
        except Exception as e:
            print(f"[REAL-TIME] Amazon error: {str(e)}")
            import traceback
            print(f"[REAL-TIME] Amazon traceback: {traceback.format_exc()}")
        
        # Search Flipkart
        print(f"[REAL-TIME] Searching Flipkart for '{product_name}'...")
        try:
            flipkart_info = self.flipkart_scraper.search_product(product_name)
            print(f"[REAL-TIME] Flipkart returned: {flipkart_info}")
            if flipkart_info and flipkart_info.get('title'):
                product_id = f"flipkart_{product_id_base}"
                results['flipkart'] = {
                    'product_id': product_id,
                    'product_name': product_name,
                    'site': 'flipkart',
                    'url': flipkart_info.get('url'),
                    'title': flipkart_info.get('title'),
                    'current_price': flipkart_info.get('price'),
                    'rating': flipkart_info.get('rating'),
                    'reviews_count': flipkart_info.get('reviews_count'),
                    'availability': flipkart_info.get('availability')
                }
                
                # Save to database
                storage.save_product(results['flipkart'])
                if flipkart_info.get('price'):
                    storage.save_price_history(product_id, 'flipkart', flipkart_info.get('price'))
                
                print(f"[REAL-TIME] Flipkart SUCCESS: {flipkart_info.get('title', 'N/A')[:50]}... - Price: ₹{flipkart_info.get('price', 'N/A')}")
            else:
                print(f"[REAL-TIME] Flipkart returned no data")
        except Exception as e:
            print(f"[REAL-TIME] Flipkart error: {str(e)}")
            import traceback
            print(f"[REAL-TIME] Flipkart traceback: {traceback.format_exc()}")
        
        print(f"[REAL-TIME] Final results: {results}")
        return results
    
    def scrape_reviews(self, product_url, site, max_reviews=10, product_id=None):
        """
        Scrape reviews for a product
        
        Args:
            product_url (str): URL of the product
            site (str): Website name (amazon/flipkart)
            max_reviews (int): Maximum number of reviews to scrape
            
        Returns:
            list: List of review dictionaries
        """
        try:
            if site == 'amazon':
                reviews = self.amazon_scraper.get_reviews(product_url, max_reviews)
            elif site == 'flipkart':
                reviews = self.flipkart_scraper.get_reviews(product_url, max_reviews)
            else:
                reviews = []
            
            # Save reviews to database
            for review in reviews:
                if review.get('review_text'):
                    review_data = {
                        'product_id': product_id or product_url,
                        'site': site,
                        'review_text': review.get('review_text', ''),
                        'rating': review.get('rating'),
                        'reviewer_name': review.get('reviewer_name', 'Anonymous'),
                        'date': datetime.now().isoformat()
                    }
                    storage.save_review(review_data)
            
            return reviews
            
        except Exception as e:
            print(f"Error scraping reviews: {str(e)}")
            return []
    
    def close(self):
        """Close all scrapers"""
        try:
            self.amazon_scraper.close()
        except:
            pass
        try:
            self.flipkart_scraper.close()
        except:
            pass


# Test function
if __name__ == "__main__":
    scraper = MainScraper()
    try:
        product_name = input("Enter product name to search: ")
        results = scraper.search_all_sites(product_name)
        
        print("\n=== Search Results ===")
        for site, data in results.items():
            print(f"\n{site.upper()}:")
            print(f"  Title: {data.get('title', 'N/A')}")
            print(f"  Price: ₹{data.get('current_price', 'N/A')}")
            print(f"  Rating: {data.get('rating', 'N/A')}")
            print(f"  Reviews: {data.get('reviews_count', 'N/A')}")
            print(f"  Availability: {data.get('availability', 'N/A')}")
            
            # Optionally scrape reviews
            if data.get('url'):
                print(f"\nScraping reviews from {site}...")
                reviews = scraper.scrape_reviews(data['url'], site, max_reviews=10)
                print(f"Found {len(reviews)} reviews")
    finally:
        scraper.close()
