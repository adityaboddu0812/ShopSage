"""
Amazon Product Scraper
Scrapes product information from Amazon India
"""

import time
import os
import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import re
import sys
import os
import random

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data.storage import storage


class AmazonScraper:
    def __init__(self):
        self.base_url = "https://www.amazon.in"
        self.driver = None
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.6167.184 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_6_4) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edg/121.0.0.0 Chrome/121.0.0.0 Safari/537.36"
        ]
    
    def _init_driver(self):
        """Initialize Chrome WebDriver"""
        if self.driver is None:
            options = webdriver.ChromeOptions()
            # Prefer visible browser to reduce bot detection; allow override via env var
            headless_env = os.getenv('SCRAPER_HEADLESS', 'false').lower()
            if headless_env in ('1', 'true', 'yes'):
                options.add_argument('--headless=new')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
            options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
            options.add_argument('--lang=en-IN,en;q=0.9')
            options.add_argument('--window-size=1200,900')
            
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=options)
            try:
                self.driver.execute_cdp_cmd(
                    "Page.addScriptToEvaluateOnNewDocument",
                    {"source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"}
                )
            except:
                pass
    
    def _apply_anti_bot_profile(self, ua):
        try:
            self.driver.execute_cdp_cmd("Network.enable", {})
            self.driver.execute_cdp_cmd("Network.setUserAgentOverride", {"userAgent": ua})
        except:
            pass
    
    def _slow_scroll(self, max_scroll=1500, step=400, pause_min=0.8, pause_max=1.6):
        try:
            pos = 0
            while pos < max_scroll:
                self.driver.execute_script(f"window.scrollTo(0, {pos});")
                time.sleep(random.uniform(pause_min, pause_max))
                pos += step
        except:
            pass
    
    def _human_pause(self, min_s=2.0, max_s=5.0):
        time.sleep(random.uniform(min_s, max_s))
    
    def scrape_product_details(self, product_url):
        """
        Scrape product details from a specific URL
        
        Args:
            product_url (str): URL of the product
            
        Returns:
            dict: Product information
        """
        self._init_driver()
        
        try:
            print(f"[DEBUG] Navigating to Amazon product URL: {product_url}")
            ua = random.choice(self.user_agents)
            self._apply_anti_bot_profile(ua)
            self._human_pause()
            self.driver.get(product_url)
            self._dismiss_consent()
            self._slow_scroll(800, 300)

            # Extract product information
            product_info = self._extract_product_info()
            product_info['url'] = product_url
            
            return product_info
            
        except Exception as e:
            print(f"Error scraping product from URL {product_url}: {str(e)}")
            return None

    def search_product(self, product_name):
        """
        Search for a product on Amazon
        
        Args:
            product_name (str): Name of the product to search
            
        Returns:
            dict: Product information
        """
        self._init_driver()
        
        try:
            # Navigate to Amazon search
            search_url = f"{self.base_url}/s?k={product_name.replace(' ', '+')}"
            self.driver.get(search_url)
            self._dismiss_consent()
            
            # Wait for search results with multiple possible selectors
            try:
                WebDriverWait(self.driver, 20).until(
                    EC.any_of(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "div.s-main-slot div.s-result-item[data-asin]:not([data-asin=''])")),
                        EC.presence_of_element_located((By.CSS_SELECTOR, "[data-asin]")),
                        EC.presence_of_element_located((By.CSS_SELECTOR, ".s-result-item"))
                    )
                )
            except:
                print("[DEBUG] No search results found, trying alternative approach")

            # Try multiple selectors for product links
            product_url = None
            link_selectors = [
                "div.s-main-slot div.s-result-item[data-asin]:not([data-asin='']) h2 a",
                "[data-asin] h2 a",
                ".s-result-item h2 a",
                "h2 a[href*='/dp/']",
                "a[href*='/dp/']"
            ]
            
            for selector in link_selectors:
                try:
                    candidates = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    for item in candidates:
                        try:
                            # Skip sponsored items
                            if "sponsored" in item.get_attribute('href', '').lower():
                                continue
                            href = item.get_attribute('href')
                            if href and '/dp/' in href:
                                product_url = href
                                print(f"[DEBUG] Found product URL: {product_url}")
                                break
                        except:
                            continue
                    if product_url:
                        break
                except Exception as e:
                    print(f"[DEBUG] Selector {selector} failed: {str(e)}")
                    continue

            if not product_url:
                raise RuntimeError("No product URL found on Amazon search page")

            # Navigate to product page
            self.driver.get(product_url)
            self._dismiss_consent()
            # Scroll a bit to trigger price rendering
            self.driver.execute_script("window.scrollTo(0, 300);")

            # Extract product information
            product_info = self._extract_product_info()
            product_info['search_query'] = product_name
            product_info['url'] = product_url
            
            return product_info
            
        except Exception as e:
            print(f"Error searching product on Amazon: {str(e)}")
            return None
    
    def _extract_product_info(self):
        """Extract product information from current page"""
        info = {
            'site': 'amazon',
            'title': None,
            'price': None,
            'rating': None,
            'reviews_count': None,
            'availability': 'Unknown'
        }
        
        try:
            # Wait for page to fully load key areas
            WebDriverWait(self.driver, 30).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "#ppd, #dp, #centerCol"))
            )

            # Extract title with multiple fallbacks
            title_selectors = [
                (By.ID, "productTitle"),
                (By.CSS_SELECTOR, "#productTitle"),
                (By.CSS_SELECTOR, "h1.a-size-large.a-spacing-none"),
                (By.CSS_SELECTOR, "#title")
            ]
            for selector_type, selector in title_selectors:
                try:
                    title_elem = self.driver.find_element(selector_type, selector)
                    info['title'] = (title_elem.text or title_elem.get_attribute('textContent') or '').strip()
                    if info['title']:
                        break
                except Exception:
                    continue
            
            # Extract price with robust selectors - prioritize main price first
            price_selectors = [
                "#corePrice_feature_div span.a-offscreen",  # Main price
                "#snsPrice span.a-offscreen",  # Special offer price
                "span.a-price.aok-align-center .a-offscreen",  # Alternative main price
                "span.a-price .a-offscreen",  # Generic price
                ".a-price-range .a-offscreen",  # Price range
                "#apex_desktop span.a-offscreen",  # Desktop price
                "#apex_desktop .a-price .a-offscreen"  # Desktop price alternative
            ]
            for selector in price_selectors:
                try:
                    price_elem = WebDriverWait(self.driver, 10).until(
                        EC.visibility_of_element_located((By.CSS_SELECTOR, selector))
                    )
                    # Get text content - prefer data attribute first (most reliable)
                    price_text = (price_elem.get_attribute('data-a-price') or
                                price_elem.get_attribute('aria-label') or 
                                price_elem.get_attribute('textContent') or 
                                price_elem.text or '').strip()
                    print(f"[DEBUG] Amazon price selector '{selector}' found: '{price_text}'")
                    parsed_price = self._parse_price(price_text)
                    if parsed_price and self._is_valid_price(parsed_price):
                        info['price'] = parsed_price
                        print(f"[DEBUG] Amazon successfully parsed price: ₹{info['price']}")
                        break
                except Exception as e:
                    print(f"[DEBUG] Amazon price selector '{selector}' failed: {str(e)}")
                    continue
            
            # If main price selectors failed, try legacy selectors
            if not info['price']:
                legacy_selectors = [
                    "#priceblock_ourprice",
                    "#priceblock_dealprice", 
                    "#priceblock_saleprice",
                    "#twister-plus-price-data-price",
                    "span.a-price-whole"
                ]
                for selector in legacy_selectors:
                    try:
                        price_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                        price_text = (price_elem.get_attribute('textContent') or price_elem.text or '').strip()
                        if not price_text:
                            # Try getting price from data attribute
                            price_text = price_elem.get_attribute('data-a-price') or price_text
                        print(f"[DEBUG] Amazon legacy price selector '{selector}' found: '{price_text}'")
                        parsed_price = self._parse_price(price_text)
                        if parsed_price and self._is_valid_price(parsed_price):
                            info['price'] = parsed_price
                            print(f"[DEBUG] Amazon successfully parsed price: ₹{info['price']}")
                            break
                    except Exception as e:
                        print(f"[DEBUG] Amazon legacy price selector '{selector}' failed: {str(e)}")
                        continue
            
            # If still no price, try to extract from page source
            if not info['price']:
                print("[DEBUG] Trying to extract price from page source...")
                try:
                    page_source = self.driver.page_source
                    # Look for price patterns in the HTML
                    price_patterns = [
                        r'data-a-price="(\d+)"',
                        r'"price":"(\d+)"',
                        r'₹\s*(\d{1,2}(?:,\d{2})*(?:\.\d{2})?)',
                        r'(\d{1,2}(?:,\d{2})*(?:\.\d{2})?)\s*₹'
                    ]
                    
                    for pattern in price_patterns:
                        matches = re.findall(pattern, page_source)
                        for match in matches:
                            try:
                                price_str = match.replace(',', '')
                                price_val = float(price_str)
                                if 100 <= price_val <= 5000000:
                                    info['price'] = price_val
                                    print(f"[DEBUG] Amazon page source price found: ₹{price_val}")
                                    break
                            except:
                                continue
                        if info['price']:
                            break
                except Exception as e:
                    print(f"[DEBUG] Page source extraction failed: {str(e)}")

            # Extract rating
            rating_selectors = [
                "#acrPopover .a-icon-alt",
                "span[data-hook='rating-out-of-text']",
                "span.a-icon-alt"
            ]
            for selector in rating_selectors:
                try:
                    rating_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    rating_text = (rating_elem.get_attribute('textContent') or rating_elem.text or '')
                    match = re.search(r"(\d+\.?\d*)", rating_text)
                    if match:
                        info['rating'] = float(match.group(1))
                        break
                except Exception:
                    continue

            # Extract reviews count
            review_selectors = [
                (By.ID, "acrCustomerReviewText"),
                (By.CSS_SELECTOR, "#acrCustomerReviewText"),
                (By.CSS_SELECTOR, "#acrCustomerReviewLink #acrCustomerReviewText")
            ]
            for selector_type, selector in review_selectors:
                try:
                    reviews_elem = self.driver.find_element(selector_type, selector)
                    reviews_text = (reviews_elem.text or reviews_elem.get_attribute('textContent') or '').strip().replace(',', '')
                    match = re.search(r"(\d+)", reviews_text)
                    if match:
                        info['reviews_count'] = int(match.group(1))
                        break
                except Exception:
                    continue

            # Extract availability
            availability_selectors = [
                (By.ID, "availability"),
                (By.CSS_SELECTOR, "#availability span"),
                (By.CSS_SELECTOR, ".a-color-success")
            ]
            for selector_type, selector in availability_selectors:
                try:
                    elem = self.driver.find_element(selector_type, selector)
                    text = (elem.text or elem.get_attribute('textContent') or '').strip().lower()
                    if 'in stock' in text:
                        info['availability'] = 'In Stock'
                        break
                    if 'out of stock' in text or 'unavailable' in text:
                        info['availability'] = 'Out of Stock'
                        break
                except Exception:
                    continue
        
        except Exception as e:
            print(f"Error extracting product info: {str(e)}")
        
        return info

    def _dismiss_consent(self):
        """Dismiss Amazon cookie/consent popups if present"""
        try:
            # Common consent buttons
            selectors = [
                (By.ID, 'sp-cc-accept'),
                (By.CSS_SELECTOR, "input#sp-cc-accept"),
                (By.CSS_SELECTOR, "#a-autoid-0-announce"),
                (By.XPATH, "//input[@name='accept' or @value='Accept' or @id='sp-cc-accept']"),
                (By.XPATH, "//button[contains(., 'Accept')]"),
            ]
            for by, sel in selectors:
                try:
                    elem = WebDriverWait(self.driver, 2).until(
                        EC.element_to_be_clickable((by, sel))
                    )
                    elem.click()
                    break
                except:
                    continue
        except:
            pass
    
    def _parse_price(self, price_text):
        """Parse price string to float"""
        try:
            print(f"[PRICE_DEBUG] Raw price text: '{price_text}'")
            
            # Clean the text first
            clean_text = price_text.strip()
            
            # Look for price formats: ₹12,999, 12,999.00, 1,00,000, etc.
            # Handle both Indian (2-digit) and International (3-digit) grouping
            price_patterns = [
                r'[₹]?\s*(\d{1,3}(?:,\d{2,3})*(?:\.\d{2})?)',  # Matches 12,999 or 1,00,000 or 12,999.00
                r'(\d{1,3}(?:,\d{2,3})*(?:\.\d{2})?)',
                r'[₹]?\s*(\d+)',  # Simple number
            ]
            
            for pattern in price_patterns:
                matches = re.findall(pattern, clean_text)
                for match in matches:
                    try:
                        # Remove commas and convert
                        price_str = match.replace(',', '')
                        price_val = float(price_str)
                        
                        if 100 <= price_val <= 5000000:
                            print(f"[PRICE_DEBUG] Valid price found: ₹{price_val}")
                            return price_val
                        else:
                            print(f"[PRICE_DEBUG] Price out of range: ₹{price_val}")
                    except:
                        continue
            
            print(f"[PRICE_DEBUG] No valid price found in: '{price_text}'")
            return None
        except Exception as e:
            print(f"[PRICE_DEBUG] Error parsing price: {str(e)}")
            return None
    
    def _is_valid_price(self, price):
        """Validate that price is reasonable (typically between 100 and 50,00,000)"""
        if price is None:
            return False
        # Check if price is within reasonable range for Indian e-commerce
        # Too high might be concatenated numbers or wrong element
        return 100 <= price <= 5000000
    
    def get_reviews(self, product_url, max_reviews=10):
        """
        Extract product reviews
        
        Args:
            product_url (str): URL of the product
            max_reviews (int): Maximum number of reviews to extract
            
        Returns:
            list: List of review dictionaries
        """
        self._init_driver()
        
        reviews = []
        
        try:
            ua = random.choice(self.user_agents)
            self._apply_anti_bot_profile(ua)
            self._human_pause()
            self.driver.get(product_url)
            try:
                self._dismiss_consent()
            except:
                pass
            try:
                WebDriverWait(self.driver, 15).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "#dp, #ppd"))
                )
            except:
                pass
            self._slow_scroll(2500, 500)
            heading_elem = None
            container = None
            try:
                heading_elem = WebDriverWait(self.driver, 6).until(
                    EC.presence_of_element_located((By.XPATH, "//*[contains(translate(normalize-space(text()), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'top reviews from india')]"))
                )
            except:
                pass
            try:
                container = WebDriverWait(self.driver, 6).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "#cm-cr-dp-review-list"))
                )
            except:
                try:
                    container = WebDriverWait(self.driver, 4).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "#reviewsMedley"))
                    )
                except:
                    container = None
            try:
                target_for_scroll = container or heading_elem
                if target_for_scroll:
                    self.driver.execute_script("arguments[0].scrollIntoView({behavior:'smooth',block:'center'});", target_for_scroll)
                    self._human_pause()
            except:
                pass
            try:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div[data-hook='review']"))
                )
            except:
                pass
            try:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, "span[data-hook='review-body']"))
                )
            except:
                pass
            review_elements = []
            try:
                scope = container if container else self.driver
                review_elements = scope.find_elements(By.CSS_SELECTOR, "div[data-hook='review']")
            except:
                review_elements = self.driver.find_elements(By.CSS_SELECTOR, "div[data-hook='review']")
            if not review_elements:
                # Fallback to legacy review container class
                review_elements = self.driver.find_elements(By.CSS_SELECTOR, "div.a-section.review.aok-relative")
            if not review_elements:
                try:
                    candidates = self.driver.find_elements(By.CSS_SELECTOR, "span[data-hook='review-body']")
                    if candidates:
                        for elem in candidates[:max_reviews]:
                            try:
                                txt = (elem.get_attribute('textContent') or elem.text or '').strip()
                                if txt:
                                    reviews.append({'review_text': txt, 'rating': None, 'reviewer_name': ''})
                            except:
                                continue
                        return reviews
                except:
                    pass
            
            for review_elem in review_elements[:max_reviews]:
                try:
                    review_text = ""
                    rating = None
                    reviewer_name = ""
                    
                    try:
                        # Try nested span within review-body as it often holds full text
                        for sel in [
                            "span[data-hook='review-body'] span",
                            "span[data-hook='review-body']",
                            "div.review-text-content span"
                        ]:
                            try:
                                review_body = review_elem.find_element(By.CSS_SELECTOR, sel)
                                candidate = (review_body.get_attribute('textContent') or review_body.text or "").strip()
                                if candidate:
                                    review_text = candidate
                                    break
                            except:
                                continue
                    except:
                        pass
                    try:
                        rating_text = ""
                        for sel in [
                            "i[data-hook='review-star-rating'] span.a-icon-alt",
                            "span[data-hook='review-star-rating']",
                            "span.a-icon-alt"
                        ]:
                            try:
                                rating_elem = review_elem.find_element(By.CSS_SELECTOR, sel)
                                rating_text = (rating_elem.get_attribute('textContent') or rating_elem.text or "").strip()
                                if rating_text:
                                    break
                            except:
                                continue
                        match = re.search(r"(\d+(\.\d+)?)", rating_text or "")
                        rating = float(match.group(1)) if match else None
                    except:
                        pass
                    try:
                        name_elem = review_elem.find_element(By.CSS_SELECTOR, "span.a-profile-name")
                        reviewer_name = name_elem.text.strip()
                    except:
                        pass
                    
                    if review_text:  # Only add if we have review text
                        reviews.append({
                            'review_text': review_text,
                            'rating': rating,
                            'reviewer_name': reviewer_name
                        })
                
                except Exception as e:
                    print(f"Error extracting review: {str(e)}")
                    continue
        
        except Exception as e:
            print(f"Error getting reviews: {str(e)}")
        
        return reviews
    
    def close(self):
        """Close the WebDriver"""
        if self.driver:
            self.driver.quit()
            self.driver = None


# Test function
if __name__ == "__main__":
    scraper = AmazonScraper()
    try:
        # Test search
        product_info = scraper.search_product("iPhone 14")
        if product_info:
            print("\nProduct Info:")
            print(f"Title: {product_info['title']}")
            print(f"Price: ₹{product_info['price']}")
            print(f"Rating: {product_info['rating']}")
            print(f"Reviews: {product_info['reviews_count']}")
            
            # Save to database
            product_data = {
                'product_id': 'amazon_' + product_info['title'][:20].replace(' ', '_'),
                'product_name': product_info['search_query'],
                'site': 'amazon',
                'url': product_info['url'],
                'title': product_info['title'],
                'current_price': product_info['price'],
                'rating': product_info['rating'],
                'reviews_count': product_info['reviews_count'],
                'availability': product_info['availability']
            }
            storage.save_product(product_data)
            storage.save_price_history(product_data['product_id'], 'amazon', product_info['price'])
            
            # Get reviews
            print("\nFetching reviews...")
            reviews = scraper.get_reviews(product_info['url'], max_reviews=10)
            print(f"Found {len(reviews)} reviews")
            
    finally:
        scraper.close()

