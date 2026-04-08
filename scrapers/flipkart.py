"""
Flipkart Product Scraper
Scrapes product information from Flipkart India
"""

import time
import os
import json
import re
import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.common.action_chains import ActionChains
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data.storage import storage


class FlipkartScraper:
    def __init__(self):
        self.base_url = "https://www.flipkart.com"
        self.driver = None
    
    def _init_driver(self):
        """Initialize Chrome WebDriver"""
        if self.driver is None:
            options = webdriver.ChromeOptions()
            headless_env = os.getenv('SCRAPER_HEADLESS', 'false').lower()
            if headless_env in ('1', 'true', 'yes'):
                options.add_argument('--headless=new')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
            options.set_capability('goog:loggingPrefs', {'performance': 'ALL'})
            options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36')
            options.add_argument('--lang=en-IN,en;q=0.9')
            options.add_argument('--window-size=1920,1080')
            
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=options)
            try:
                self.driver.execute_cdp_cmd('Network.enable', {})
            except Exception:
                pass
    
    def _extract_title_fallback(self):
        """Fallback methods to get product title when UI classes change"""
        title = None
        try:
            # Try OpenGraph and meta tags
            for selector in ['meta[property="og:title"]', 'meta[name="title"]', 'meta[name="og:title"]']:
                try:
                    elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    content = elem.get_attribute("content")
                    if content and content.strip():
                        title = content.strip()
                        break
                except Exception:
                    continue
        except Exception:
            pass
        if title:
            return title
        try:
            # Try JSON-LD Product schema
            scripts = self.driver.find_elements(By.CSS_SELECTOR, 'script[type="application/ld+json"]')
            for s in scripts:
                try:
                    data = s.get_attribute("textContent") or s.get_attribute("innerText") or ""
                    data = data.strip()
                    if not data:
                        continue
                    obj = json.loads(data)
                    if isinstance(obj, list):
                        for it in obj:
                            if isinstance(it, dict) and (it.get("@type") == "Product" or it.get("@type") == "schema:Product"):
                                name = it.get("name")
                                if name:
                                    return str(name).strip()
                    elif isinstance(obj, dict) and (obj.get("@type") == "Product" or obj.get("@type") == "schema:Product"):
                        name = obj.get("name")
                        if name:
                            return str(name).strip()
                except Exception:
                    continue
        except Exception:
            pass
        try:
            # Fallback to document.title
            doc_title = (self.driver.title or "").strip()
            if doc_title:
                for suffix in ["- Flipkart", " | Flipkart", " : Flipkart"]:
                    if doc_title.endswith(suffix):
                        doc_title = doc_title[: -len(suffix)].strip()
                if doc_title:
                    return doc_title
        except Exception:
            pass
        try:
            # Derive from URL slug
            url = self.driver.current_url
            m = re.search(r"/([^/]+)/p/", url)
            if m:
                slug = m.group(1).replace("-", " ").strip()
                if slug:
                    return slug
        except Exception:
            pass
        return None
    
    def _click_overall_chip(self):
        try:
            # Prefer the chip row container that also has other chip labels (e.g., Camera)
            containers = self.driver.find_elements(By.XPATH,
                "//div[.//*[translate(normalize-space(.),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz')='overall'] and "
                ".//*[translate(normalize-space(.),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz')='camera']]"
            )
        except:
            containers = []
        target = None
        if containers:
            try:
                overall_nodes = containers[0].find_elements(By.XPATH, ".//*[translate(normalize-space(.),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz')='overall']")
            except:
                overall_nodes = []
            for el in overall_nodes:
                try:
                    if not el.is_displayed():
                        continue
                    target = self.driver.execute_script("""
                        var n = arguments[0];
                        while(n && n !== document.body){
                            var s = window.getComputedStyle(n);
                            if(s.cursor==='pointer' || n.tagName==='BUTTON' || n.tagName==='A'){
                                return n;
                            }
                            n = n.parentElement;
                        }
                        return arguments[0];
                    """, el)
                    if target:
                        break
                except:
                    continue
        else:
            try:
                chips = self.driver.find_elements(By.XPATH, "//*[translate(normalize-space(.),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz')='overall']")
            except:
                chips = []
            for el in chips:
                try:
                    if not el.is_displayed():
                        continue
                    target = self.driver.execute_script("""
                        var n = arguments[0];
                        while(n && n !== document.body){
                            var s = window.getComputedStyle(n);
                            if(s.cursor==='pointer' || n.tagName==='BUTTON' || n.tagName==='A'){
                                return n;
                            }
                            n = n.parentElement;
                        }
                        return arguments[0];
                    """, el)
                    if target:
                        break
                except:
                    continue
        if target:
            try:
                self.driver.execute_script("arguments[0].scrollIntoView({behavior:'instant',block:'center'});", target)
                ActionChains(self.driver).move_to_element(target).pause(0.15).click().perform()
                print("[DEBUG] Clicked 'Overall' via ActionChains")
                return
            except:
                pass
            try:
                self.driver.execute_script("arguments[0].scrollIntoView({behavior:'smooth',block:'center'});", target)
            except:
                pass
            try:
                self.driver.execute_script("arguments[0].click();", target)
                print("[DEBUG] Clicked 'Overall' via JS click")
            except:
                try:
                    target.click()
                    print("[DEBUG] Clicked 'Overall' via WebElement click")
                except:
                    try:
                        self.driver.execute_script("""
                            var el=arguments[0];
                            var r=el.getBoundingClientRect();
                            el.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,clientX:r.left+r.width/2,clientY:r.top+r.height/2}));
                            el.dispatchEvent(new MouseEvent('mouseup',{bubbles:true,clientX:r.left+r.width/2,clientY:r.top+r.height/2}));
                            el.dispatchEvent(new MouseEvent('click',{bubbles:true,clientX:r.left+r.width/2,clientY:r.top+r.height/2}));
                        """, target)
                    except:
                        pass
        else:
            # As a final fallback, use URL params to force 'Overall'
            try:
                self._ensure_reviews_params()
            except:
                pass
    
    def _resolve_short_url(self, url):
        try:
            import urllib.request as _ur
            req = _ur.Request(url, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
            })
            with _ur.urlopen(req, timeout=10) as resp:
                final = resp.geturl()
                return final or url
        except Exception:
            return url
    
    def _ensure_reviews_params(self):
        try:
            import urllib.parse as _up
            url = self.driver.current_url
            if "product-reviews" in url:
                parts = _up.urlsplit(url)
                qs = dict(_up.parse_qsl(parts.query))
                changed = False
                if qs.get("aid") != "overall":
                    qs["aid"] = "overall"
                    changed = True
                if qs.get("sortOrder") != "MOST_HELPFUL":
                    qs["sortOrder"] = "MOST_HELPFUL"
                    changed = True
                if qs.get("certifiedBuyer") != "false":
                    qs["certifiedBuyer"] = "false"
                    changed = True
                if changed:
                    new_query = _up.urlencode(qs)
                    new_url = _up.urlunsplit((parts.scheme, parts.netloc, parts.path, new_query, parts.fragment))
                    self.driver.get(new_url)
                    time.sleep(1.0)
        except:
            pass
    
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
            print(f"[DEBUG] Navigating to Flipkart product URL: {product_url}")
            target_url = product_url
            try:
                if "dl.flipkart.com" in product_url:
                    target_url = self._resolve_short_url(product_url)
            except Exception:
                target_url = product_url
            self.driver.get(target_url)
            try:
                WebDriverWait(self.driver, 20).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "#container"))
                )
            except Exception:
                pass
            
            # Close login popup if it appears (reusing logic from search)
            try:
                WebDriverWait(self.driver, 5).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "body"))
                )
                # Try common close buttons
                for selector in [
                    "button._2KpZ6l._2doB4z",  # older style
                    "button[aria-label='Close']",
                    "button._2KpZ6l._2HKlqd._3AWRsL",  # new style
                ]:
                    try:
                        btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                        btn.click()
                        break
                    except Exception:
                        continue
            except Exception:
                pass
            
            try:
                cur = self.driver.current_url
            except Exception:
                cur = ""
            if ("/p/" not in cur and "product" not in cur):
                try:
                    candidates = []
                    try:
                        candidates = self.driver.find_elements(By.CSS_SELECTOR, "a[href*='/p/']")
                    except Exception:
                        candidates = []
                    if not candidates:
                        try:
                            meta = self.driver.find_element(By.CSS_SELECTOR, "meta[property='og:url']")
                            href = meta.get_attribute("content") or ""
                            if href:
                                self.driver.get(href)
                                WebDriverWait(self.driver, 10).until(EC.url_contains("/p/"))
                        except Exception:
                            pass
                    else:
                        for link in candidates:
                            try:
                                href = link.get_attribute("href") or ""
                                if "/p/" in href:
                                    self.driver.get(href)
                                    WebDriverWait(self.driver, 10).until(EC.url_contains("/p/"))
                                    break
                            except Exception:
                                continue
                except Exception:
                    pass

            # Scroll a bit to ensure price renders
            self.driver.execute_script("window.scrollTo(0, 250);")

            # Extract product information
            product_info = self._extract_product_info()
            product_info['url'] = product_url
            
            return product_info
            
        except Exception as e:
            print(f"Error scraping product from URL {product_url}: {str(e)}")
            return None

    def search_product(self, product_name):
        """
        Search for a product on Flipkart
        
        Args:
            product_name (str): Name of the product to search
            
        Returns:
            dict: Product information
        """
        self._init_driver()
        
        try:
            # Navigate to Flipkart search
            search_url = f"{self.base_url}/search?q={product_name.replace(' ', '+')}"
            self.driver.get(search_url)
            
            # Close login popup if it appears
            try:
                WebDriverWait(self.driver, 5).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "body"))
                )
                # Try common close buttons
                for selector in [
                    "button._2KpZ6l._2doB4z",  # older style
                    "button[aria-label='Close']",
                    "button._2KpZ6l._2HKlqd._3AWRsL",  # new style
                ]:
                    try:
                        btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                        btn.click()
                        break
                    except Exception:
                        continue
            except Exception:
                pass

            # Wait for search results containers with multiple possible selectors
            try:
                WebDriverWait(self.driver, 20).until(
                    EC.any_of(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "[data-id]")),
                        EC.presence_of_element_located((By.CSS_SELECTOR, "a._1fQZEK")),
                        EC.presence_of_element_located((By.CSS_SELECTOR, "a.s1Q9rs")),
                        EC.presence_of_element_located((By.CSS_SELECTOR, "a[href*='/p/']"))
                    )
                )
            except:
                print("[DEBUG] No Flipkart search results found, trying alternative approach")

            # Try multiple result link patterns depending on category layout
            product_url = None
            selectors = [
                "a._1fQZEK",           # phones/electronics card
                "a.s1Q9rs",            # grid items (many categories)
                "[data-id] a._1fQZEK",
                "[data-id] a",
                "a[href*='/p/']",      # any product link
                "a[href*='flipkart.com/']"  # any flipkart link
            ]
            for sel in selectors:
                try:
                    candidates = self.driver.find_elements(By.CSS_SELECTOR, sel)
                    for link in candidates:
                        try:
                            href = link.get_attribute('href')
                            if href and ('/p/' in href or 'flipkart.com' in href):
                                product_url = href
                                print(f"[DEBUG] Found Flipkart product URL: {product_url}")
                                break
                        except:
                            continue
                    if product_url:
                        break
                except Exception as e:
                    print(f"[DEBUG] Flipkart selector {sel} failed: {str(e)}")
                    continue

            if not product_url:
                raise RuntimeError("No product URL found on Flipkart search page")

            # Navigate to product page
            self.driver.get(product_url)
            # Scroll a bit to ensure price renders
            self.driver.execute_script("window.scrollTo(0, 250);")

            # Extract product information
            product_info = self._extract_product_info()
            product_info['search_query'] = product_name
            product_info['url'] = product_url
            
            return product_info
            
        except Exception as e:
            print(f"Error searching product on Flipkart: {str(e)}")
            return None
    
    def _extract_product_info(self):
        """Extract product information from current page"""
        info = {
            'site': 'flipkart',
            'title': None,
            'price': None,
            'rating': None,
            'reviews_count': None,
            'availability': 'Unknown'
        }
        
        try:
            # Ensure product layout is loaded
            WebDriverWait(self.driver, 20).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "#container"))
            )

            # Extract title with multiple fallbacks
            title_selectors = [
                "span.B_NuCI",
                "h1.YUhWwL",
                "h1._2rQP1z",
                ".VU-ZEz",
                "h1.yhB1nd",  # New selector
                "h1 span",
                "h1"
            ]
            for selector in title_selectors:
                try:
                    title_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    info['title'] = (title_elem.text or title_elem.get_attribute('textContent') or '').strip()
                    if info['title']:
                        break
                except Exception:
                    continue
            if not info['title']:
                fallback_title = self._extract_title_fallback()
                if fallback_title:
                    info['title'] = fallback_title

            # Extract price with robust selectors - prioritize main price
            price_selectors = [
                "div._30jeq3._16Jk6d",  # Main price with updated class
                "div._30jeq3",  # Main price class
                "div.Nx9bqj",   # New common price class on Flipkart
                "div.Nx9bqj.CxhGGd", # Another variation
                "div._1_WHN1",
                "div[class*='_30jeq3']",
                "div[class*='Nx9bqj']"
            ]
            for selector in price_selectors:
                try:
                    price_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    price_text = (price_elem.text or price_elem.get_attribute('textContent') or '').strip()
                    print(f"[DEBUG] Flipkart price selector '{selector}' found: '{price_text}'")
                    parsed_price = self._parse_price(price_text)
                    if parsed_price and self._is_valid_price(parsed_price):
                        info['price'] = parsed_price
                        print(f"[DEBUG] Flipkart successfully parsed price: ₹{info['price']}")
                        break
                except Exception as e:
                    print(f"[DEBUG] Flipkart price selector '{selector}' failed: {str(e)}")
                    continue
            
            # If main price selectors failed, try alternative selectors
            if not info['price']:
                alt_selectors = [
                    "div._25b18c",
                    "div[class*='_25b18c']",
                    "._1vC4OE._3qD9Mz",
                    "span[class*='_30jeq3']",
                    "div.cqxUop"
                ]
                for selector in alt_selectors:
                    try:
                        price_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                        price_text = (price_elem.text or price_elem.get_attribute('textContent') or '').strip()
                        print(f"[DEBUG] Flipkart alt price selector '{selector}' found: '{price_text}'")
                        parsed_price = self._parse_price(price_text)
                        if parsed_price and self._is_valid_price(parsed_price):
                            info['price'] = parsed_price
                            print(f"[DEBUG] Flipkart successfully parsed price: ₹{info['price']}")
                            break
                    except Exception as e:
                        print(f"[DEBUG] Flipkart alt price selector '{selector}' failed: {str(e)}")
                        continue

            # Fallback: Search by text content '₹'
            if not info['price']:
                try:
                    # Find all elements containing '₹'
                    # Exclude elements with 'off', 'save', 'discount', 'emi' to avoid false positives
                    currency_elems = self.driver.find_elements(By.XPATH, "//*[contains(text(), '₹') and not(contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'off')) and not(contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'save')) and not(contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'emi'))]")
                    
                    # Sort elements by font size (largest first) to prioritize main price
                    # This requires a bit of JS
                    try:
                        currency_elems.sort(key=lambda x: float(x.value_of_css_property('font-size').replace('px', '')), reverse=True)
                    except:
                        pass # If sorting fails, just use document order

                    for elem in currency_elems:
                        # Check visibility
                        if not elem.is_displayed():
                            continue
                        
                        text = elem.text.strip()
                        
                        # Check if it's a struck-through price (MRP)
                        try:
                            is_strikethrough = self.driver.execute_script(
                                "return window.getComputedStyle(arguments[0]).textDecoration.includes('line-through');", 
                                elem
                            )
                            if is_strikethrough:
                                continue
                        except:
                            pass
                            
                        parsed = self._parse_price(text)
                        if parsed and self._is_valid_price(parsed):
                             info['price'] = parsed
                             print(f"[DEBUG] Found price via text search: {text} -> {parsed}")
                             break
                except Exception as e:
                    print(f"[DEBUG] Text search for price failed: {str(e)}")

            # Extract rating
            rating_selectors = [
                "div.XQDdHH",         # New 2024/2025 rating class
                "div._3LWZlK",        # Older rating class
                "span._2d4LTz",
                "div[class*='XQDdHH']",
                "div[class*='_3LWZlK']",
                "div.ipqd2A"          # Another variation
            ]
            for selector in rating_selectors:
                try:
                    rating_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    rating_text = (rating_elem.text or rating_elem.get_attribute('textContent') or '').strip()
                    try:
                        info['rating'] = float(rating_text)
                        break
                    except Exception:
                        continue
                except Exception:
                    continue

            # Fallback for Rating: Search for typical rating pattern "4.x"
            if not info['rating']:
                try:
                    # Find elements that look like a rating (digit.digit)
                    potential_ratings = self.driver.find_elements(By.XPATH, "//*[string-length(text()) < 5 and contains(text(), '.')]")
                    for elem in potential_ratings:
                        if not elem.is_displayed():
                            continue
                        text = elem.text.strip()
                        if re.match(r"^[1-5]\.\d$", text):
                            # It looks like a rating, check if it has a star sibling or parent with star
                            # This is a heuristic
                            info['rating'] = float(text)
                            print(f"[DEBUG] Found rating via text search: {text}")
                            break
                except Exception:
                    pass

            # Extract reviews count
            review_selectors = [
                "span.Wphh3N",        # New 2024/2025 reviews class
                "span._2_R_DZ",       # Older reviews class
                "span._13vcmD",
                "span._1_Lers",
                "span.Y1HWO0"         # Another variation
            ]
            for selector in review_selectors:
                try:
                    reviews_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    reviews_text = (reviews_elem.text or reviews_elem.get_attribute('textContent') or '').strip().replace(',', '')
                    # Patterns like '12,345 Ratings & 1,234 Reviews'
                    match = re.search(r"(\d+)\s*Reviews", reviews_text, re.IGNORECASE)
                    if match:
                        info['reviews_count'] = int(match.group(1))
                        break
                    # Fallback: look for second number if two numbers exist (Ratings & Reviews)
                    numbers = re.findall(r"(\d+)", reviews_text)
                    if len(numbers) >= 2:
                        info['reviews_count'] = int(numbers[1])
                        break
                    elif len(numbers) == 1:
                        info['reviews_count'] = int(numbers[0])
                        break
                except Exception:
                    continue

            # Fallback for Reviews: Search for text containing "Reviews"
            if not info['reviews_count']:
                try:
                    review_elems = self.driver.find_elements(By.XPATH, "//*[contains(text(), 'Reviews') or contains(text(), 'reviews')]")
                    for elem in review_elems:
                        if not elem.is_displayed():
                            continue
                        text = elem.text.strip().replace(',', '')
                        match = re.search(r"(\d+)\s*Reviews", text, re.IGNORECASE)
                        if match:
                            info['reviews_count'] = int(match.group(1))
                            print(f"[DEBUG] Found reviews count via text search: {info['reviews_count']}")
                            break
                except Exception:
                    pass

            # Extract availability
            availability_selectors = [
                "div._3wmLth",
                "div._3iqT4T",
                "div._1FCPBl",
                "span._1VwRyh",
                ".b8aZiT",
                "div._16FRp0",
                "div.gUuXy-",
                "div._2wBvNm",
                "div[class*='availability']",
                "span[class*='availability']",
            ]
            for selector in availability_selectors:
                try:
                    elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    text = (elem.text or elem.get_attribute('textContent') or '').strip().lower()
                    if any(x in text for x in ['out of stock', 'sold out', 'currently unavailable', 'unavailable', 'notify me']):
                        info['availability'] = 'Out of Stock'
                        break
                    if any(x in text for x in ['in stock', 'available', 'buy now']):
                        info['availability'] = 'In Stock'
                        break
                except Exception:
                    continue

            # Fallback: check presence of Buy Now / Add to Cart buttons
            if info['availability'] == 'Unknown':
                try:
                    buy_buttons = self.driver.find_elements(
                        By.XPATH,
                        "//button[contains(translate(.,'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'buy now') or contains(translate(.,'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'add to cart')]"
                    )
                    visible_buy = any(btn.is_displayed() for btn in buy_buttons)
                    if visible_buy:
                        info['availability'] = 'In Stock'
                    else:
                        # If "Notify Me" button exists, mark as out of stock
                        notify_buttons = self.driver.find_elements(
                            By.XPATH,
                            "//button[contains(translate(.,'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'notify me')]"
                        )
                        if any(btn.is_displayed() for btn in notify_buttons):
                            info['availability'] = 'Out of Stock'
                except Exception:
                    pass
        
        except Exception as e:
            print(f"Error extracting product info: {str(e)}")
        
        return info
    
    def _parse_price(self, price_text):
        """Parse price string to float"""
        try:
            print(f"[PRICE_DEBUG] Raw Flipkart price text: '{price_text}'")
            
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
                        
                        # Validate reasonable price range for phones/electronics
                        if 100 <= price_val <= 5000000:
                            print(f"[PRICE_DEBUG] Valid Flipkart price found: ₹{price_val}")
                            return price_val
                        else:
                            print(f"[PRICE_DEBUG] Flipkart price out of range: ₹{price_val}")
                    except:
                        continue
            
            print(f"[PRICE_DEBUG] No valid Flipkart price found in: '{price_text}'")
            return None
        except Exception as e:
            print(f"[PRICE_DEBUG] Error parsing Flipkart price: {str(e)}")
            return None
    
    def _is_valid_price(self, price):
        """Validate that price is reasonable (typically between 100 and 50,00,000)"""
        if price is None:
            return False
        # Check if price is within reasonable range for Indian e-commerce
        # Too high might be concatenated numbers or wrong element
        return 100 <= price <= 5000000
    
    def _extract_reviews_from_network(self, max_reviews=10):
        out = []
        seen = set()
        try:
            logs = []
            try:
                logs = self.driver.get_log('performance')
            except Exception:
                logs = []
            for entry in logs:
                if len(out) >= max_reviews:
                    break
                try:
                    msg = json.loads(entry.get('message', '{}'))
                except Exception:
                    continue
                try:
                    m = msg.get('message', {})
                    method = m.get('method', '')
                    params = m.get('params', {})
                except Exception:
                    continue
                if method != 'Network.responseReceived':
                    continue
                try:
                    resp = params.get('response', {})
                    mime = resp.get('mimeType', '')
                    url = resp.get('url', '')
                    req_id = params.get('requestId')
                except Exception:
                    continue
                if not req_id or 'json' not in mime.lower():
                    continue
                body = None
                try:
                    body = self.driver.execute_cdp_cmd('Network.getResponseBody', {'requestId': req_id})
                except Exception:
                    body = None
                if not body or not isinstance(body, dict):
                    continue
                raw = body.get('body') or ''
                if not raw:
                    continue
                data = None
                try:
                    data = json.loads(raw)
                except Exception:
                    continue
                stack = [data]
                while stack and len(out) < max_reviews:
                    cur = stack.pop()
                    if isinstance(cur, dict):
                        keys = list(cur.keys())
                        if any(k.lower() in ('comment','reviewtext','text','review','content') for k in keys):
                            text_val = None
                            for k in keys:
                                v = cur.get(k)
                                if isinstance(v, str) and len(v.strip()) >= 10:
                                    text_val = v.strip()
                                    break
                            if text_val:
                                norm = " ".join(text_val.split())
                                if norm not in seen:
                                    rating_val = None
                                    name_val = ""
                                    for rk in ('rating','ratingv2','stars','star','ratingValue'):
                                        rv = cur.get(rk)
                                        try:
                                            if isinstance(rv, (int, float, str)):
                                                rating_val = float(str(rv).strip())
                                                break
                                        except Exception:
                                            continue
                                    for nk in ('author','username','user','name','reviewer'):
                                        nv = cur.get(nk)
                                        if isinstance(nv, str) and nv.strip():
                                            name_val = nv.strip()
                                            break
                                    out.append({'review_text': text_val, 'rating': rating_val, 'reviewer_name': name_val})
                                    seen.add(norm)
                                    if len(out) >= max_reviews:
                                        break
                        for v in cur.values():
                            if isinstance(v, (dict, list)):
                                stack.append(v)
                    elif isinstance(cur, list):
                        for v in cur:
                            if isinstance(v, (dict, list)):
                                stack.append(v)
        except Exception:
            pass
        return out
    
    def _get_page_pid(self):
        pid = None
        try:
            url = self.driver.current_url
            m = re.search(r"[?&]pid=([A-Z0-9]+)", url)
            if m:
                pid = m.group(1)
        except Exception:
            pid = None
        if not pid:
            try:
                src = self.driver.page_source or ""
                m2 = re.search(r"\"pid\"\\s*:\\s*\"([A-Z0-9]+)\"", src)
                if m2:
                    pid = m2.group(1)
            except Exception:
                pid = None
        return pid
    
    def _fetch_reviews_api_json(self, max_reviews=10):
        out = []
        seen = set()
        try:
            pid = self._get_page_pid()
            if not pid:
                return out
            sess = requests.Session()
            try:
                for c in self.driver.get_cookies():
                    try:
                        sess.cookies.set(c.get('name'), c.get('value'), domain=c.get('domain'), path=c.get('path'))
                    except Exception:
                        continue
            except Exception:
                pass
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
                "Accept": "application/json",
                "Accept-Language": "en-IN,en;q=0.9",
                "Referer": self.driver.current_url
            }
            base = f"https://www.flipkart.com/api/3/product/reviews?pid={pid}&aid=overall&sortOrder=MOST_HELPFUL&certifiedBuyer=false"
            pages = [1,2,3]
            for p in pages:
                if len(out) >= max_reviews:
                    break
                url = base + f"&page={p}"
                try:
                    resp = sess.get(url, headers=headers, timeout=12)
                    if resp.status_code != 200:
                        continue
                    data = resp.json()
                except Exception:
                    continue
                items = []
                try:
                    def walk(x):
                        if isinstance(x, dict):
                            keys = set(x.keys())
                            if any(k in keys for k in ['reviewText','comment','text']):
                                items.append(x)
                            for v in x.values():
                                walk(v)
                        elif isinstance(x, list):
                            for v in x:
                                walk(v)
                    walk(data)
                except Exception:
                    items = []
                for it in items:
                    if len(out) >= max_reviews:
                        break
                    txt = ""
                    for key in ['reviewText','comment','text']:
                        val = it.get(key)
                        if isinstance(val, str) and val.strip():
                            txt = val.strip()
                            break
                    if not txt or len(txt) < 15:
                        continue
                    norm = " ".join(txt.split())
                    if norm in seen:
                        continue
                    rating = None
                    for rk in ['rating','ratingValue','value']:
                        rv = it.get(rk)
                        try:
                            rating = float(str(rv))
                            break
                        except Exception:
                            continue
                    name = ""
                    for nk in ['author','reviewer','userName','name']:
                        nv = it.get(nk)
                        if isinstance(nv, str) and nv.strip():
                            name = nv.strip()
                            break
                    out.append({'review_text': txt, 'rating': rating, 'reviewer_name': name})
                    seen.add(norm)
        except Exception:
            pass
        return out
    
    def _fetch_reviews_via_http(self, max_reviews=10):
        out = []
        seen = set()
        try:
            rev_url = self._derive_reviews_url()
            if not rev_url:
                return out
            sess = requests.Session()
            try:
                for c in self.driver.get_cookies():
                    try:
                        sess.cookies.set(c.get('name'), c.get('value'), domain=c.get('domain'), path=c.get('path'))
                    except Exception:
                        continue
            except Exception:
                pass
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
                "Accept-Language": "en-IN,en;q=0.9",
            }
            resp = sess.get(rev_url, headers=headers, timeout=12)
            if resp.status_code != 200 or not resp.text:
                return out
            soup = BeautifulSoup(resp.text, "html.parser")
            cards = []
            cards.extend(soup.select("div._2wzgFH"))
            if not cards:
                cards.extend(soup.select("div._1AtVbE"))
            if not cards:
                cards.extend(soup.select("li[data-testid='review-card'], div[data-testid='review-card']"))
            body_selectors = [
                "div.t-ZTKy span",
                "div.t-ZTKy",
                "p._2-N8zT",
                "div[data-testid='review-comment']",
                "p[data-testid='review-comment']",
                "p[data-testid='review-content']",
            ]
            for card in cards:
                if len(out) >= max_reviews:
                    break
                body = None
                for sel in body_selectors:
                    body = card.select_one(sel)
                    if body:
                        break
                if not body:
                    continue
                txt = (body.get_text() or "").strip()
                if not txt:
                    continue
                norm = " ".join(txt.split())
                if norm in seen:
                    continue
                rating_val = None
                name_val = ""
                r_el = card.select_one("div._3LWZlK") or card.select_one("div.XQDdHH")
                if r_el:
                    rt = (r_el.get_text() or "").strip()
                    try:
                        rating_val = float(rt)
                    except Exception:
                        m = re.search(r"([0-5](?:\\.\\d)?)", rt)
                        rating_val = float(m.group(1)) if m else None
                n_el = card.select_one("p._2sc7ZR") or card.select_one("span._2sc7ZR") or card.select_one("span._2V5amh") or card.select_one("div._2V5amh")
                if n_el:
                    name_val = (n_el.get_text() or "").strip()
                out.append({"review_text": txt, "rating": rating_val, "reviewer_name": name_val})
                seen.add(norm)
            if len(out) < max_reviews:
                body_elems = soup.select("div.t-ZTKy")
                for elem in body_elems:
                    if len(out) >= max_reviews:
                        break
                    txt = (elem.get_text() or "").strip()
                    if not txt:
                        continue
                    norm = " ".join(txt.split())
                    if norm in seen:
                        continue
                    out.append({"review_text": txt, "rating": None, "reviewer_name": ""})
                    seen.add(norm)
        except Exception:
            pass
        return out
    
    def _extract_reviews_by_heading(self, max_reviews=10):
        out = []
        seen = set()
        try:
            root = None
            try:
                root = WebDriverWait(self.driver, 6).until(
                    EC.presence_of_element_located((By.XPATH, "//*[contains(normalize-space(text()), 'User reviews sorted by')]"))
                )
            except Exception:
                root = None
            container = None
            try:
                if root:
                    container = self.driver.execute_script("return arguments[0].parentElement", root)
            except Exception:
                container = None
            targets = []
            try:
                scope = container if container else self.driver
                targets = scope.find_elements(By.XPATH, ".//p|.//div|.//span")
            except Exception:
                targets = []
            for n in targets:
                if len(out) >= max_reviews:
                    break
                try:
                    t = (n.get_attribute('textContent') or n.text or "").strip()
                    if not t:
                        continue
                    tt = " ".join(t.split())
                    if tt in seen:
                        continue
                    if any(x in tt.lower() for x in ['user reviews sorted by', 'certified buyer', 'flipkart customer', 'most helpful', 'latest', 'positive', 'negative']):
                        continue
                    if len(tt) < 20:
                        continue
                    out.append({'review_text': tt, 'rating': None, 'reviewer_name': ''})
                    seen.add(tt)
                except Exception:
                    continue
        except Exception:
            pass
        return out
    
    def _derive_reviews_url(self):
        try:
            import urllib.parse as _up
            url = self.driver.current_url
            pid_match = re.search(r"[?&]pid=([A-Z0-9]+)", url)
            itm_match = re.search(r"/(itm[0-9a-z]+)", url)
            pid = pid_match and pid_match.group(1)
            itm = itm_match and itm_match.group(1)
            if not (pid and itm):
                try:
                    canon = self.driver.find_element(By.CSS_SELECTOR, "link[rel='canonical']").get_attribute("href") or ""
                except Exception:
                    canon = ""
                if canon:
                    pid_match = re.search(r"[?&]pid=([A-Z0-9]+)", canon)
                    itm_match = re.search(r"/(itm[0-9a-z]+)", canon)
                    pid = pid or (pid_match and pid_match.group(1))
                    itm = itm or (itm_match and itm_match.group(1))
            if not pid:
                try:
                    src = self.driver.page_source or ""
                except Exception:
                    src = ""
                if src:
                    m = re.search(r"\"pid\"\\s*:\\s*\"([A-Z0-9]+)\"", src)
                    if m:
                        pid = m.group(1)
            if pid and itm:
                qs = {'pid': pid, 'aid': 'overall', 'sortOrder': 'MOST_HELPFUL', 'certifiedBuyer': 'false'}
                return f"https://www.flipkart.com/product-reviews/{itm}?{_up.urlencode(qs)}"
            if pid and not itm:
                qs = {'pid': pid, 'aid': 'overall', 'sortOrder': 'MOST_HELPFUL', 'certifiedBuyer': 'false'}
                return f"https://www.flipkart.com/product-reviews/{pid}?{_up.urlencode(qs)}"
        except Exception:
            pass
        return None
    
    def get_reviews(self, product_url, max_reviews=10, anchor_texts=None):
        """
        Extract product reviews
        
        Args:
            product_url (str): URL of the product
            max_reviews (int): Maximum number of reviews to extract
            anchor_texts (list[str]): Optional list of known review text snippets to anchor on
            
        Returns:
            list: List of review dictionaries
        """
        self._init_driver()
        
        if anchor_texts is None:
            try:
                env_anchor = os.getenv('SCRAPER_ANCHOR')
                if env_anchor and isinstance(env_anchor, str) and env_anchor.strip():
                    anchor_texts = [env_anchor.strip()]
            except Exception:
                pass
        
        reviews = []
        seen_texts = set()
        declared_count = None
        
        try:
            self.driver.get(product_url)
            try:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "body"))
                )
            except:
                pass
            navigated = False
            navigate_allowed = os.getenv('SCRAPER_FK_NAVIGATE_REVIEWS', 'false').lower() in ('1', 'true', 'yes')
            try:
                direct_section = self._extract_reviews_ratings_section(max_reviews)
                for r in direct_section:
                    tx = (r.get('review_text') or '').strip()
                    if not tx:
                        continue
                    norm = " ".join(tx.split())
                    if norm in seen_texts:
                        continue
                    reviews.append(r)
                    seen_texts.add(norm)
                if len(reviews) >= max_reviews:
                    return reviews
            except:
                pass
            try:
                if len(reviews) < max_reviews:
                    direct_js = self._extract_reviews_js_text_harvest(max_reviews - len(reviews))
                    for r in direct_js:
                        tx = (r.get('review_text') or '').strip()
                        if not tx:
                            continue
                        norm = " ".join(tx.split())
                        if norm in seen_texts:
                            continue
                        reviews.append(r)
                        seen_texts.add(norm)
            except:
                pass
            try:
                if navigate_allowed:
                    link = WebDriverWait(self.driver, 8).until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, "a[href*='product-reviews'], a[href*='/reviews']"))
                    )
                    self.driver.execute_script("arguments[0].scrollIntoView({behavior:'smooth',block:'center'});", link)
                    try:
                        link.click()
                    except:
                        self.driver.execute_script("arguments[0].click();", link)
                    time.sleep(2)
                    navigated = True
            except:
                pass
            if not navigated:
                try:
                    if navigate_allowed:
                        btn = WebDriverWait(self.driver, 8).until(
                            EC.presence_of_element_located((By.XPATH,
                                "//*[contains(translate(normalize-space(.),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'show all reviews') or "
                                "contains(translate(@aria-label,'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'show all reviews') or "
                                "contains(translate(normalize-space(.),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'view all reviews')]"
                            ))
                        )
                        self.driver.execute_script("arguments[0].scrollIntoView({behavior:'smooth',block:'center'});", btn)
                        try:
                            anchor = self.driver.execute_script("return arguments[0].closest('a,button')", btn)
                        except:
                            anchor = None
                        target = anchor if anchor else btn
                        href = None
                        try:
                            href = target.get_attribute('href')
                        except:
                            href = None
                        if href:
                            self.driver.get(href)
                            navigated = True
                        else:
                            try:
                                self.driver.execute_script("arguments[0].click();", target)
                                navigated = True
                            except:
                                try:
                                    target.click()
                                    navigated = True
                                except:
                                    pass
                        time.sleep(2)
                        try:
                            WebDriverWait(self.driver, 5).until(EC.url_contains("product-reviews"))
                        except:
                            pass
                except:
                    pass
            if not navigated:
                try:
                    if navigate_allowed:
                        import urllib.parse as _up
                        url = self.driver.current_url
                        pid_match = re.search(r"[?&]pid=([A-Z0-9]+)", url)
                        itm_match = re.search(r"/(itm[0-9a-z]+)", url)
                        pid = pid_match.group(1) if pid_match else None
                        itm = itm_match.group(1) if itm_match else None
                        if itm and pid:
                            rev_url = f"https://www.flipkart.com/product-reviews/{itm}?pid={pid}"
                        elif pid:
                            rev_url = f"https://www.flipkart.com/product-reviews/{pid}?pid={pid}"
                        else:
                            rev_url = None
                        if rev_url:
                            self.driver.get(rev_url)
                            time.sleep(2)
                            navigated = True
                except:
                    pass
            if not navigated:
                try:
                    if navigate_allowed:
                        derived = self._derive_reviews_url()
                        if derived:
                            self.driver.get(derived)
                            time.sleep(2)
                            navigated = True
                except Exception:
                    pass
            try:
                WebDriverWait(self.driver, 8).until(
                    EC.any_of(
                        EC.presence_of_element_located((By.XPATH, "//*[contains(normalize-space(text()), 'Reviews')]")),
                        EC.presence_of_element_located((By.CSS_SELECTOR, "div._2wzgFH, div._1AtVbE, div[class*='col']"))
                    )
                )
            except:
                pass
            try:
                if navigate_allowed and navigated:
                    self._ensure_reviews_params()
            except:
                pass
            try:
                if navigate_allowed and navigated:
                    self._click_overall_chip()
                    time.sleep(1.2)
            except:
                pass
            # Additional guard: click Most Helpful tab to surface visible cards
            try:
                if navigate_allowed and navigated:
                    most_helpful = WebDriverWait(self.driver, 6).until(
                        EC.element_to_be_clickable((By.XPATH, "//*[translate(normalize-space(.),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz')='most helpful']"))
                    )
                    try:
                        ActionChains(self.driver).move_to_element(most_helpful).pause(0.1).click().perform()
                    except:
                        try:
                            self.driver.execute_script("arguments[0].click();", most_helpful)
                        except:
                            try:
                                most_helpful.click()
                            except:
                                pass
                    time.sleep(0.8)
            except:
                pass
            # Move view to Reviews heading if present
            try:
                reviews_heading = WebDriverWait(self.driver, 6).until(
                    EC.presence_of_element_located((By.XPATH, "//*[contains(normalize-space(text()), 'Reviews') or contains(normalize-space(text()), 'Ratings & Reviews')]"))
                )
                try:
                    self.driver.execute_script("arguments[0].scrollIntoView({behavior:'smooth',block:'center'});", reviews_heading)
                except:
                    pass
                try:
                    txt = (reviews_heading.get_attribute('textContent') or reviews_heading.text or "").strip().replace(",", "")
                    import re as _re
                    m = _re.search(r"(\d+)\s*Reviews", txt, _re.IGNORECASE)
                    if m:
                        declared_count = int(m.group(1))
                except:
                    pass
            except:
                pass
            try:
                WebDriverWait(self.driver, 8).until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div._1AtVbE, div[class*='_1AtVbE']"))
                )
            except:
                pass
            # Deep scroll to load cards if lazy loaded
            try:
                for y in range(300, 3600, 300):
                    self.driver.execute_script(f"window.scrollTo(0, {y});")
                    time.sleep(0.4)
            except:
                pass
            # Slow scroll to load more review cards
            try:
                for y in range(300, 1500, 300):
                    self.driver.execute_script(f"window.scrollTo(0, {y});")
                    time.sleep(0.8)
            except:
                pass
            try:
                WebDriverWait(self.driver, 8).until(
                    EC.any_of(
                        EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div.t-ZTKy")),
                        EC.presence_of_all_elements_located((By.XPATH, "//button[normalize-space(text())='more' or normalize-space(text())='Show more' or normalize-space(text())='Read more']"))
                    )
                )
            except:
                pass
            # Ensure "Overall" filter is active on the reviews page, then prefer "Most Helpful"
            try:
                overall_chip = WebDriverWait(self.driver, 8).until(
                    EC.element_to_be_clickable((By.XPATH, "//*[normalize-space(text())='Overall']"))
                )
                try:
                    self.driver.execute_script("arguments[0].scrollIntoView({behavior:'smooth',block:'center'});", overall_chip)
                except:
                    pass
                try:
                    self.driver.execute_script("arguments[0].click();", overall_chip)
                except:
                    try:
                        overall_chip.click()
                    except:
                        pass
                time.sleep(0.8)
            except:
                pass
            try:
                most_helpful = WebDriverWait(self.driver, 6).until(
                    EC.element_to_be_clickable((By.XPATH, "//*[normalize-space(text())='Most Helpful']"))
                )
                try:
                    self.driver.execute_script("arguments[0].scrollIntoView({behavior:'smooth',block:'center'});", most_helpful)
                except:
                    pass
                try:
                    self.driver.execute_script("arguments[0].click();", most_helpful)
                except:
                    try:
                        most_helpful.click()
                    except:
                        pass
                time.sleep(0.8)
            except:
                pass
            try:
                more_btns = self.driver.find_elements(By.XPATH, "//button[normalize-space(text())='more' or normalize-space(text())='Show more' or normalize-space(text())='Read more'] | //a[normalize-space(text())='more' or normalize-space(text())='Show more' or normalize-space(text())='Read more']")
                for mb in more_btns[:10]:
                    try:
                        self.driver.execute_script("arguments[0].scrollIntoView({behavior:'smooth',block:'center'});", mb)
                        self.driver.execute_script("arguments[0].click();", mb)
                        time.sleep(0.3)
                    except:
                        continue
            except:
                pass
            try:
                WebDriverWait(self.driver, 6).until(
                    EC.any_of(
                        EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'Certified Buyer')]")),
                        EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'Verified Purchase')]")),
                        EC.presence_of_element_located((By.XPATH, "//*[contains(normalize-space(text()), 'User reviews sorted by')]"))
                    )
                )
            except:
                pass
            review_elements = self.driver.find_elements(By.CSS_SELECTOR, "div._2wzgFH")
            if not review_elements:
                review_elements = self.driver.find_elements(By.CSS_SELECTOR, "div._1AtVbE")
            if not review_elements:
                review_elements = self.driver.find_elements(By.CSS_SELECTOR, "div.col")
            if not review_elements:
                try:
                    review_elements = self.driver.find_elements(By.XPATH, "//div[.//p[contains(normalize-space(.), 'Verified Buyer')] or .//p[contains(normalize-space(.), 'Certified Buyer')] or .//p[contains(normalize-space(.), 'Verified Purchase')]]")
                except:
                    review_elements = []
            if not review_elements:
                try:
                    review_elements = self.driver.find_elements(By.CSS_SELECTOR, "div[data-testid='review-card'], li[data-testid='review-card']")
                except:
                    review_elements = []
            if not review_elements:
                try:
                    review_elements = self.driver.find_elements(By.XPATH, "//div[contains(@data-testid,'review')] | //li[contains(@data-testid,'review')]")
                except:
                    review_elements = []
            
            body_selectors = [
                "div.t-ZTKy span",
                "div.t-ZTKy",
                "p._2-N8zT",
                "div._6KIGI6",
                "div._27MZC0",
                "div.ZmyHeo",
                "div[data-testid='review-comment']",
                "div[class*='review'] p",
                "div[class*='comment']",
                "p[data-testid='review-comment']",
                "p[data-testid='review-content']",
            ]
            # Also search by contains() for obfuscated class variants
            body_contains_selectors = [
                "//div[contains(@class,'t-ZTKy')]//span",
                "//div[contains(@class,'t-ZTKy')]",
                "//p[contains(@class,'_2-N8zT')]",
                "//div[contains(@class,'_6KIGI6')]",
                "//div[contains(@class,'_27MZC0')]",
                "//div[contains(@class,'ZmyHeo')]",
                "//*[@data-testid='review-comment']",
                "//div[contains(@class,'review')]//p",
                "//div[contains(@class,'comment')]",
                "//*[@data-testid='review-content']",
                "//div[.//p[contains(normalize-space(.), 'Verified Purchase')]]//p",
            ]
            body_candidates = []
            try:
                for sel in body_selectors:
                    elems = self.driver.find_elements(By.CSS_SELECTOR, sel)
                    if elems:
                        body_candidates.extend(elems)
                if not body_candidates:
                    for xpath in body_contains_selectors:
                        elems = self.driver.find_elements(By.XPATH, xpath)
                        if elems:
                            body_candidates.extend(elems)
            except:
                pass
            if not body_candidates:
                for card in review_elements:
                    try:
                        for sel in body_selectors:
                            try:
                                elem = card.find_element(By.CSS_SELECTOR, sel)
                                body_candidates.append(elem)
                                break
                            except:
                                continue
                        if not body_candidates:
                            for xpath in body_contains_selectors:
                                try:
                                    elem = card.find_element(By.XPATH, xpath)
                                    body_candidates.append(elem)
                                    break
                                except:
                                    continue
                    except:
                        continue
            if not body_candidates:
                # Heuristic: use cards identified by presence of "Certified Buyer"
                try:
                    card_candidates = self.driver.find_elements(By.XPATH, "//div[.//p[contains(normalize-space(.), 'Certified Buyer')]]")
                except:
                    card_candidates = []
                for card in card_candidates:
                    try:
                        for xpath in body_contains_selectors:
                            try:
                                elem = card.find_element(By.XPATH, xpath)
                                body_candidates.append(elem)
                                break
                            except:
                                continue
                    except:
                        continue
            # Primary: iterate explicit review cards and extract body, rating, and name within the card
            for card in review_elements:
                try:
                    if len(reviews) >= max_reviews:
                        break
                    body_elem = None
                    for sel in body_selectors:
                        try:
                            body_elem = card.find_element(By.CSS_SELECTOR, sel)
                            break
                        except:
                            continue
                    if not body_elem:
                        for xpath in body_contains_selectors:
                            try:
                                body_elem = card.find_element(By.XPATH, xpath)
                                break
                            except:
                                continue
                    if not body_elem:
                        continue
                    review_text = (body_elem.get_attribute('textContent') or body_elem.text or "").strip()
                    if not review_text:
                        continue
                    norm = " ".join(review_text.split())
                    if norm in seen_texts:
                        continue
                    rating = None
                    reviewer_name = ""
                    try:
                        r_el = card.find_element(By.CSS_SELECTOR, "div._3LWZlK, div.XQDdHH")
                        rating_text = (r_el.get_attribute('textContent') or r_el.text or "").strip()
                        rating = float(rating_text) if rating_text else None
                    except:
                        try:
                            r_el2 = card.find_element(By.XPATH, ".//*[contains(text(),'★')][1]")
                            rt = (r_el2.get_attribute('textContent') or r_el2.text or "").strip()
                            m = re.search(r"([0-5](?:\\.\\d)?)", rt)
                            rating = float(m.group(1)) if m else None
                        except:
                            pass
                    try:
                        n_el = card.find_element(By.CSS_SELECTOR, "p._2sc7ZR, span._2sc7ZR, span._2V5amh, div._2V5amh")
                        reviewer_name = (n_el.get_attribute('textContent') or n_el.text or "").strip()
                    except:
                        try:
                            n_el2 = card.find_element(By.XPATH, ".//*[contains(text(),'Verified Buyer') or contains(text(),'Certified Buyer') or contains(text(),'Verified Purchase')]/preceding::*[self::p or self::span][1]")
                            reviewer_name = (n_el2.get_attribute('textContent') or n_el2.text or "").strip()
                        except:
                            pass
                    reviews.append({
                        'review_text': review_text,
                        'rating': rating,
                        'reviewer_name': reviewer_name
                    })
                    seen_texts.add(norm)
                except:
                    continue
            # Heuristic fallback: if still low yield, derive longest meaningful text within Certified Buyer cards
            if len(reviews) < max_reviews:
                try:
                    card_candidates = self.driver.find_elements(By.XPATH, "//div[.//p[contains(normalize-space(.), 'Certified Buyer')]]")
                except:
                    card_candidates = []
                for card in card_candidates:
                    try:
                        if len(reviews) >= max_reviews:
                            break
                        texts = []
                        nodes = card.find_elements(By.XPATH, ".//p|.//div|.//span")
                        for n in nodes:
                            t = (n.get_attribute('textContent') or n.text or "").strip()
                            if not t:
                                continue
                            if 'Certified Buyer' in t or 'Helpful' in t or 'Report' in t:
                                continue
                            if len(t) >= 10:
                                texts.append(t)
                        if texts:
                            longest = max(texts, key=len)
                            norm_longest = " ".join(longest.split())
                            if norm_longest not in seen_texts:
                                reviews.append({
                                    'review_text': longest,
                                    'rating': None,
                                    'reviewer_name': ''
                                })
                                seen_texts.add(norm_longest)
                    except:
                        continue
            
            limit = max_reviews
            used = len(reviews)
            for elem in body_candidates:
                if used >= limit:
                    break
                try:
                    review_text = (elem.get_attribute('textContent') or elem.text or "").strip()
                    if not review_text:
                        continue
                    norm = " ".join(review_text.split())
                    if norm in seen_texts:
                        continue
                    rating = None
                    reviewer_name = ""
                    try:
                        parent = elem.find_element(By.XPATH, "./ancestor::*[contains(@class,'_2wzgFH') or contains(@class,'col')][1]")
                    except:
                        parent = None
                    try:
                        tgt = parent if parent else self.driver
                        r_el = tgt.find_element(By.CSS_SELECTOR, "div._3LWZlK, div.XQDdHH")
                        rating_text = (r_el.get_attribute('textContent') or r_el.text or "").strip()
                        rating = float(rating_text) if rating_text else None
                    except:
                        try:
                            r_el2 = (parent if parent else self.driver).find_element(By.XPATH, ".//*[contains(text(),'★')][1]")
                            rt = (r_el2.get_attribute('textContent') or r_el2.text or "").strip()
                            m = re.search(r"([0-5](?:\\.\\d)?)", rt)
                            rating = float(m.group(1)) if m else None
                        except:
                            pass
                    try:
                        tgt = parent if parent else self.driver
                        n_el = tgt.find_element(By.CSS_SELECTOR, "p._2sc7ZR, span._2sc7ZR, span._2V5amh, div._2V5amh")
                        reviewer_name = (n_el.get_attribute('textContent') or n_el.text or "").strip()
                    except:
                        try:
                            n_el2 = (parent if parent else self.driver).find_element(By.XPATH, ".//*[contains(text(),'Verified Buyer') or contains(text(),'Certified Buyer') or contains(text(),'Verified Purchase')]/preceding::*[self::p or self::span][1]")
                            reviewer_name = (n_el2.get_attribute('textContent') or n_el2.text or "").strip()
                        except:
                            pass
                    reviews.append({
                        'review_text': review_text,
                        'rating': rating,
                        'reviewer_name': reviewer_name
                    })
                    seen_texts.add(norm)
                    used += 1
                except Exception as e:
                    print(f"Error extracting review: {str(e)}")
                    continue
            
            if not reviews:
                try:
                    body_elems = self.driver.find_elements(By.CSS_SELECTOR, "div.t-ZTKy")
                    for elem in body_elems[:max_reviews]:
                        try:
                            txt = (elem.get_attribute('textContent') or elem.text or "").strip()
                            if not txt:
                                continue
                            norm_txt = " ".join(txt.split())
                            if norm_txt in seen_texts:
                                continue
                            rating_val = None
                            name_val = ""
                            try:
                                parent = elem.find_element(By.XPATH, "./ancestor::*[contains(@class,'_2wzgFH')][1]")
                            except:
                                parent = None
                            try:
                                tgt = parent if parent else self.driver
                                r_el = tgt.find_element(By.CSS_SELECTOR, "div._3LWZlK")
                                rating_text = (r_el.get_attribute('textContent') or r_el.text or "").strip()
                                rating_val = float(rating_text) if rating_text else None
                            except:
                                pass
                            try:
                                tgt = parent if parent else self.driver
                                n_el = tgt.find_element(By.CSS_SELECTOR, "p._2sc7ZR")
                                name_val = (n_el.get_attribute('textContent') or n_el.text or "").strip()
                            except:
                                pass
                            reviews.append({
                                'review_text': txt,
                                'rating': rating_val,
                                'reviewer_name': name_val
                            })
                            seen_texts.add(norm_txt)
                        except:
                            continue
                except:
                    pass
        
        except Exception as e:
            print(f"Error getting reviews: {str(e)}")
        
        try:
            if len(reviews) < max_reviews:
                remaining = max_reviews - len(reviews)
                net_items = self._extract_reviews_from_network(remaining)
                for it in net_items:
                    if len(reviews) >= max_reviews:
                        break
                    tx = (it.get('review_text') or '').strip()
                    if not tx:
                        continue
                    norm = " ".join(tx.split())
                    if norm in seen_texts:
                        continue
                    reviews.append({'review_text': tx, 'rating': it.get('rating'), 'reviewer_name': it.get('reviewer_name','')})
                    seen_texts.add(norm)
        except Exception:
            pass
        
        try:
            if len(reviews) < max_reviews:
                remaining = max_reviews - len(reviews)
                if anchor_texts:
                    try:
                        cards = self._find_review_cards_by_text(anchor_texts, limit=remaining)
                    except Exception:
                        cards = []
                    for card in cards:
                        if len(reviews) >= max_reviews:
                            break
                        try:
                            body_elem = None
                            for sel in ["div.t-ZTKy span","div.t-ZTKy","p._2-N8zT","div._6KIGI6","div._27MZC0","div.ZmyHeo","div[data-testid='review-comment']","p[data-testid='review-comment']","p[data-testid='review-content']"]:
                                try:
                                    body_elem = card.find_element(By.CSS_SELECTOR, sel)
                                    break
                                except:
                                    continue
                            if not body_elem:
                                for xpath in ["//div[contains(@class,'t-ZTKy')]//span","//div[contains(@class,'t-ZTKy')]", "//p[contains(@class,'_2-N8zT')]", "//*[@data-testid='review-comment']", "//*[@data-testid='review-content']"]:
                                    try:
                                        body_elem = card.find_element(By.XPATH, xpath)
                                        break
                                    except:
                                        continue
                            if not body_elem:
                                continue
                            tx = (body_elem.get_attribute('textContent') or body_elem.text or "").strip()
                            if not tx:
                                continue
                            norm = " ".join(tx.split())
                            if norm in seen_texts:
                                continue
                            rating = None
                            reviewer_name = ""
                            try:
                                r_el = card.find_element(By.CSS_SELECTOR, "div._3LWZlK, div.XQDdHH")
                                rt = (r_el.get_attribute('textContent') or r_el.text or "").strip()
                                rating = float(rt) if rt else None
                            except:
                                try:
                                    r_el2 = card.find_element(By.XPATH, ".//*[contains(text(),'★')][1]")
                                    rt = (r_el2.get_attribute('textContent') or r_el2.text or "").strip()
                                    m = re.search(r"([0-5](?:\\.\\d)?)", rt)
                                    rating = float(m.group(1)) if m else None
                                except:
                                    pass
                            try:
                                n_el = card.find_element(By.CSS_SELECTOR, "p._2sc7ZR, span._2sc7ZR, span._2V5amh, div._2V5amh")
                                reviewer_name = (n_el.get_attribute('textContent') or n_el.text or "").strip()
                            except:
                                try:
                                    n_el2 = card.find_element(By.XPATH, ".//*[contains(text(),'Verified Buyer') or contains(text(),'Certified Buyer') or contains(text(),'Verified Purchase')]/preceding::*[self::p or self::span][1]")
                                    reviewer_name = (n_el2.get_attribute('textContent') or n_el2.text or "").strip()
                                except:
                                    pass
                            reviews.append({'review_text': tx, 'rating': rating, 'reviewer_name': reviewer_name})
                            seen_texts.add(norm)
                        except:
                            continue
        except Exception:
            pass
        
        try:
            if len(reviews) < max_reviews:
                remaining = max_reviews - len(reviews)
                http_items = self._fetch_reviews_via_http(remaining)
                for it in http_items:
                    if len(reviews) >= max_reviews:
                        break
                    tx = (it.get('review_text') or '').strip()
                    if not tx:
                        continue
                    norm = " ".join(tx.split())
                    if norm in seen_texts:
                        continue
                    reviews.append({'review_text': tx, 'rating': it.get('rating'), 'reviewer_name': it.get('reviewer_name','')})
                    seen_texts.add(norm)
        except Exception:
            pass
        
        try:
            if len(reviews) < max_reviews:
                remaining = max_reviews - len(reviews)
                api_items = self._fetch_reviews_api_json(remaining)
                for it in api_items:
                    if len(reviews) >= max_reviews:
                        break
                    tx = (it.get('review_text') or '').strip()
                    if not tx:
                        continue
                    norm = " ".join(tx.split())
                    if norm in seen_texts:
                        continue
                    reviews.append({'review_text': tx, 'rating': it.get('rating'), 'reviewer_name': it.get('reviewer_name','')})
                    seen_texts.add(norm)
        except Exception:
            pass
        
        return reviews
    
    def _extract_reviews_ratings_section(self, max_reviews=10):
        out = []
        seen = set()
        try:
            try:
                WebDriverWait(self.driver, 6).until(
                    EC.presence_of_element_located((By.XPATH, "//*[contains(normalize-space(text()), 'Ratings and reviews') or contains(normalize-space(text()), 'Ratings & Reviews')]"))
                )
            except:
                pass
            try:
                sec = self.driver.find_element(By.XPATH, "//*[contains(normalize-space(text()), 'Ratings and reviews') or contains(normalize-space(text()), 'Ratings & Reviews')]")
            except:
                sec = None
            scope = None
            try:
                if sec:
                    scope = self.driver.execute_script("return arguments[0].parentElement", sec)
            except:
                scope = None
            try:
                if scope:
                    self.driver.execute_script("arguments[0].scrollIntoView({behavior:'smooth',block:'center'});", sec)
            except:
                pass
            try:
                for y in range(200, 1200, 200):
                    self.driver.execute_script(f"window.scrollTo(0, {y});")
                    time.sleep(0.3)
            except:
                pass
            cards = []
            try:
                base = scope if scope else self.driver
                cards = base.find_elements(By.XPATH, ".//div[.//*[contains(normalize-space(.),'★')] or .//div[.//*[contains(normalize-space(.),'Certified Buyer')] or .//*[contains(normalize-space(.),'Verified Purchase')] or .//*[contains(normalize-space(.),'Verified Buyer')]]")
            except:
                cards = []
            if not cards:
                try:
                    cards = self.driver.find_elements(By.XPATH, "//div[.//p[contains(normalize-space(.), 'Certified Buyer')]]")
                except:
                    cards = []
            if not cards:
                try:
                    cards = self.driver.find_elements(By.XPATH, "//div[.//p[contains(normalize-space(.), 'Reviewer')]]")
                except:
                    cards = []
            if not cards:
                try:
                    cards = self.driver.find_elements(By.XPATH, "//div[.//*[contains(normalize-space(.), 'ago')]]")
                except:
                    cards = []
            body_xpaths = [
                ".//p",
                ".//div[contains(@class,'css-') and string-length(normalize-space(.))>0]",
                ".//span"
            ]
            for card in cards:
                if len(out) >= max_reviews:
                    break
                try:
                    btxt = ""
                    body = None
                    for xp in body_xpaths:
                        try:
                            cand = card.find_elements(By.XPATH, xp)
                        except:
                            cand = []
                        best = None
                        for c in cand:
                            t = (c.get_attribute('textContent') or c.text or "").strip()
                            if not t:
                                continue
                            if any(s in t for s in ['Certified Buyer', 'Verified Purchase', 'Verified Buyer']):
                                continue
                            if len(t) >= 20:
                                if not best or len(t) > len(best):
                                    best = t
                        if best:
                            btxt = best
                            break
                    if not btxt:
                        continue
                    norm = " ".join(btxt.split())
                    if norm in seen:
                        continue
                    rating = None
                    name = ""
                    try:
                        rnode = card.find_element(By.XPATH, ".//*[contains(normalize-space(.),'★')][1]")
                        rt = (rnode.get_attribute('textContent') or rnode.text or "").strip()
                        m = re.search(r"([0-5](?:\\.\\d)?)", rt)
                        rating = float(m.group(1)) if m else None
                    except:
                        pass
                    try:
                        n_el = card.find_element(By.XPATH, ".//*[contains(normalize-space(.),'Certified Buyer') or contains(normalize-space(.),'Verified Purchase') or contains(normalize-space(.),'Verified Buyer')]/preceding::*[self::p or self::span][1]")
                        name = (n_el.get_attribute('textContent') or n_el.text or "").strip()
                    except:
                        pass
                    out.append({'review_text': btxt, 'rating': rating, 'reviewer_name': name})
                    seen.add(norm)
                except:
                    continue
        except:
            pass
        return out
    
    def _extract_reviews_js_text_harvest(self, max_reviews=10):
        out = []
        seen = set()
        try:
            js = """
            const result = [];
            const blacklist = /Certified Buyer|Verified Purchase|Verified Buyer|Most Helpful|Latest|Positive|Negative|Ratings and reviews|Ratings & Reviews|Show all reviews|Notify Me|Login|Wishlist|Become a Seller|Flipkart/i;
            const root = document.getElementById('container') || document.body;
            let sec = null;
            const candidates = root.querySelectorAll('h2,h3,div,span');
            for(const el of candidates){
              const txt = (el.textContent||'').trim();
              if(/ratings and reviews/i.test(txt) || /ratings & reviews/i.test(txt)){
                sec = el;
                break;
              }
            }
            if(!sec){
              return [];
            }
            const secRect = sec.getBoundingClientRect();
            let bottom = null;
            const btnAll = Array.from(root.querySelectorAll('*')).find(e => /show all reviews/i.test((e.textContent||'').trim()));
            if(btnAll){
              bottom = btnAll.getBoundingClientRect().bottom;
            } else {
              const notifyBtn = Array.from(root.querySelectorAll('*')).find(e => /notify me/i.test((e.textContent||'').trim()));
              if(notifyBtn){
                bottom = notifyBtn.getBoundingClientRect().top;
              }
            }
            if(!bottom) bottom = secRect.top + 1400;
            const nodes = root.querySelectorAll('p,div,span');
            for(const n of nodes){
              const r = n.getBoundingClientRect();
              if(r.top < secRect.top - 10) continue;
              if(r.top > bottom + 10) continue;
              const t = (n.textContent||'').trim();
              if(!t) continue;
              if(blacklist.test(t)) continue;
              if(t.length < 30) continue;
              result.push(t);
              if(result.length >= 120) break;
            }
            const uniq = [];
            const seenSet = new Set();
            for(const t of result){
              const norm = t.replace(/\\s+/g,' ').trim();
              if(!seenSet.has(norm)){
                uniq.push(norm);
                seenSet.add(norm);
              }
              if(uniq.length>=50) break;
            }
            const out = [];
            for(const t of uniq){
              out.push({review_text:t, rating:null, reviewer_name:''});
            }
            return out;
            """
            items = self.driver.execute_script(js) or []
            for it in items:
              if len(out) >= max_reviews:
                  break
              tx = (it.get('review_text') or '').strip()
              if not tx:
                  continue
              norm = " ".join(tx.split())
              if norm in seen:
                  continue
              out.append({'review_text': tx, 'rating': it.get('rating'), 'reviewer_name': it.get('reviewer_name','')})
              seen.add(norm)
        except Exception:
            pass
        return out
    
    def _find_review_cards_by_text(self, anchor_texts, limit=5):
        cards = []
        try:
            canon_texts = []
            for t in anchor_texts:
                if isinstance(t, str):
                    s = " ".join(t.strip().split()).lower()
                    s = re.sub(r"[^a-z0-9\\s]", "", s)
                    if len(s) > 10:
                        canon_texts.append(s[:80])
            if not canon_texts:
                return cards
            try:
                WebDriverWait(self.driver, 6).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "body"))
                )
            except:
                pass
            found_nodes = []
            for ct in canon_texts:
                try:
                    xpath = f"//*[contains(translate(normalize-space(.),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'), '{ct}')]"
                    elems = self.driver.find_elements(By.XPATH, xpath)
                    for e in elems:
                        found_nodes.append(e)
                        if len(found_nodes) >= limit:
                            break
                except:
                    continue
                if len(found_nodes) >= limit:
                    break
            for node in found_nodes:
                try:
                    card = None
                    try:
                        card = self.driver.execute_script("return arguments[0].closest('div._2wzgFH, div._1AtVbE, li[data-testid=\"review-card\"], div[data-testid=\"review-card\"]')", node)
                    except:
                        card = None
                    if not card:
                        try:
                            card = node.find_element(By.XPATH, "./ancestor::*[contains(@class,'_2wzgFH') or contains(@class,'_1AtVbE')][1]")
                        except:
                            card = None
                    if card:
                        cards.append(card)
                        if len(cards) >= limit:
                            break
                except:
                    continue
        except Exception:
            pass
        return cards
    
    def close(self):
        """Close the WebDriver"""
        if self.driver:
            self.driver.quit()
            self.driver = None


# Test function
if __name__ == "__main__":
    scraper = FlipkartScraper()
    try:
        import sys as _sys
        if len(_sys.argv) >= 3 and _sys.argv[1] == "--url":
            url = _sys.argv[2]
            anchor = None
            if len(_sys.argv) >= 5 and _sys.argv[3] == "--anchor":
                anchor = _sys.argv[4]
            info = scraper.scrape_product_details(url)
            print("=== Product ===")
            print("Title:", info and info.get("title"))
            print("Price:", info and info.get("price"))
            print("Rating:", info and info.get("rating"))
            print("ReviewsCount:", info and info.get("reviews_count"))
            print("Availability:", info and info.get("availability"))
            print("=== Reviews ===")
            rv = scraper.get_reviews(url, max_reviews=15, anchor_texts=[anchor] if anchor else None)
            print("Fetched:", len(rv))
            for i, r in enumerate(rv[:5], 1):
                print(f"{i}. rating={r.get('rating')} reviewer={r.get('reviewer_name','')}")
                t = (r.get("review_text","") or "").replace("\n"," ").strip()
                print(t[:200])
                print("---")
            try:
                pid = 'flipkart_' + ((info.get('title') or 'product')[:20].replace(' ', '_'))
                for r in rv:
                    storage.save_review({
                        'product_id': pid,
                        'site': 'flipkart',
                        'review_text': r.get('review_text',''),
                        'rating': r.get('rating'),
                        'reviewer_name': r.get('reviewer_name','')
                    })
                print(f"Saved {len(rv)} reviews for {pid}")
            except Exception as e:
                print(f"Save reviews error: {str(e)}")
        else:
            product_info = scraper.search_product("Samsung Galaxy S21")
            if product_info:
                print("\nProduct Info:")
                print(f"Title: {product_info['title']}")
                print(f"Price: ₹{product_info['price']}")
                print(f"Rating: {product_info['rating']}")
                print(f"Reviews: {product_info['reviews_count']}")
                product_data = {
                    'product_id': 'flipkart_' + product_info['title'][:20].replace(' ', '_'),
                    'product_name': product_info['search_query'],
                    'site': 'flipkart',
                    'url': product_info['url'],
                    'title': product_info['title'],
                    'current_price': product_info['price'],
                    'rating': product_info['rating'],
                    'reviews_count': product_info['reviews_count'],
                    'availability': product_info['availability']
                }
                storage.save_product(product_data)
                storage.save_price_history(product_data['product_id'], 'flipkart', product_info['price'])
                print("\nFetching reviews...")
                reviews = scraper.get_reviews(product_info['url'], max_reviews=10)
                print(f"Found {len(reviews)} reviews")
                try:
                    for r in reviews:
                        storage.save_review({
                            'product_id': product_data['product_id'],
                            'site': 'flipkart',
                            'review_text': r.get('review_text',''),
                            'rating': r.get('rating'),
                            'reviewer_name': r.get('reviewer_name','')
                        })
                    print(f"Saved {len(reviews)} reviews to CSV")
                except Exception as e:
                    print(f"Save reviews error: {str(e)}")
    finally:
        scraper.close()

