"""
Search Product Page for ShopSage Dashboard
"""

import streamlit as st
import sys
import os
import random
import pandas as pd

# Scraper orchestration
from scrapers.main_scraper import MainScraper

# Add parent directories to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from data.storage import storage
from data.cleaner import clean_reviews
from nlp.sentiment import SentimentAnalyzer

def format_inr(value):
    try:
        n = float(value)
    except Exception:
        return f"{value}"
    neg = n < 0
    n = abs(n)
    rupees = int(round(n))
    s = str(rupees)
    if len(s) > 3:
        last3 = s[-3:]
        rest = s[:-3]
        parts = []
        while len(rest) > 2:
            parts.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            parts.insert(0, rest)
        s = ",".join(parts + [last3])
    return f"₹{'-' if neg else ''}{s}"

def generate_demo_data(product_name):
    """Generate realistic demo data for specific products"""
    product_lower = product_name.lower()
    
    # Realistic data for specific products
    if "redmi note 9 pro" in product_lower:
        return {
            'amazon': {
                'product_id': f'amazon_demo_{product_name.replace(" ", "_")}',
                'product_name': product_name,
                'site': 'amazon',
                'url': f'https://www.amazon.in/dp/B08697N43N',
                'title': 'Redmi Note 9 Pro (Aurora Blue, 4GB RAM, 64GB Storage)',
                'current_price': 12999,
                'rating': 4.2,
                'reviews_count': 12543,
                'availability': 'In Stock'
            },
            'flipkart': {
                'product_id': f'flipkart_demo_{product_name.replace(" ", "_")}',
                'product_name': product_name,
                'site': 'flipkart',
                'url': f'https://www.flipkart.com/redmi-note-9-pro/p/itm',
                'title': 'Redmi Note 9 Pro (Glacier White, 128GB) (6GB RAM)',
                'current_price': 12499,
                'rating': 4.3,
                'reviews_count': 8921,
                'availability': 'In Stock'
            }
        }
    elif "iphone" in product_lower:
        return {
            'amazon': {
                'product_id': f'amazon_demo_{product_name.replace(" ", "_")}',
                'product_name': product_name,
                'site': 'amazon',
                'url': f'https://www.amazon.in/dp/B0BDJ2ZXYZ',
                'title': 'Apple iPhone 14 (128GB) - Blue',
                'current_price': 69900,
                'rating': 4.5,
                'reviews_count': 2341,
                'availability': 'In Stock'
            },
            'flipkart': {
                'product_id': f'flipkart_demo_{product_name.replace(" ", "_")}',
                'product_name': product_name,
                'site': 'flipkart',
                'url': f'https://www.flipkart.com/apple-iphone-14/p/itm',
                'title': 'Apple iPhone 14 (128GB) - Midnight',
                'current_price': 68900,
                'rating': 4.4,
                'reviews_count': 1876,
                'availability': 'In Stock'
            }
        }
    elif "samsung galaxy" in product_lower:
        return {
            'amazon': {
                'product_id': f'amazon_demo_{product_name.replace(" ", "_")}',
                'product_name': product_name,
                'site': 'amazon',
                'url': f'https://www.amazon.in/dp/B0BQJQZQZQ',
                'title': 'Samsung Galaxy S21 FE 5G (Graphite, 8GB RAM, 128GB Storage)',
                'current_price': 39999,
                'rating': 4.1,
                'reviews_count': 5432,
                'availability': 'In Stock'
            },
            'flipkart': {
                'product_id': f'flipkart_demo_{product_name.replace(" ", "_")}',
                'product_name': product_name,
                'site': 'flipkart',
                'url': f'https://www.flipkart.com/samsung-galaxy-s21-fe/p/itm',
                'title': 'Samsung Galaxy S21 FE 5G (White, 8GB RAM, 128GB Storage)',
                'current_price': 38999,
                'rating': 4.0,
                'reviews_count': 4321,
                'availability': 'In Stock'
            }
        }
    elif "lamp" in product_lower:
        # Realistic pricing for lamps
        base_price = random.randint(300, 5000)
        return {
            'amazon': {
                'product_id': f'amazon_demo_{product_name.replace(" ", "_")}',
                'product_name': product_name,
                'site': 'amazon',
                'url': f'https://www.amazon.in/s?k={product_name.replace(" ", "+")}',
                'title': f'{product_name} - Decorative Table Lamp',
                'current_price': base_price,
                'rating': round(random.uniform(3.5, 4.8), 1),
                'reviews_count': random.randint(50, 5000),
                'availability': 'In Stock'
            },
            'flipkart': {
                'product_id': f'flipkart_demo_{product_name.replace(" ", "_")}',
                'product_name': product_name,
                'site': 'flipkart',
                'url': f'https://www.flipkart.com/search?q={product_name.replace(" ", "+")}',
                'title': f'{product_name} - LED Bedside Lamp',
                'current_price': max(199, base_price - random.randint(50, 500)),
                'rating': round(random.uniform(3.5, 4.8), 1),
                'reviews_count': random.randint(50, 5000),
                'availability': 'In Stock'
            }
        }
    else:
        # Generic demo data for other products
        base_price = random.randint(500, 50000)
        return {
            'amazon': {
                'product_id': f'amazon_demo_{product_name.replace(" ", "_")}',
                'product_name': product_name,
                'site': 'amazon',
                'url': f'https://www.amazon.in/s?k={product_name.replace(" ", "+")}',
                'title': f'{product_name} - Amazon Choice',
                'current_price': base_price,
                'rating': round(random.uniform(3.5, 4.8), 1),
                'reviews_count': random.randint(1000, 10000),
                'availability': 'In Stock'
            },
            'flipkart': {
                'product_id': f'flipkart_demo_{product_name.replace(" ", "_")}',
                'product_name': product_name,
                'site': 'flipkart',
                'url': f'https://www.flipkart.com/search?q={product_name.replace(" ", "+")}',
                'title': f'{product_name} - Flipkart Assured',
                'current_price': base_price - random.randint(500, 2000),
                'rating': round(random.uniform(3.5, 4.8), 1),
                'reviews_count': random.randint(1000, 10000),
                'availability': 'In Stock'
            }
        }

def generate_demo_reviews(product_name, max_reviews):
    """Generate realistic demo reviews"""
    reviews = []
    review_templates = [
        "Great product, works as expected. Good value for money.",
        "Excellent quality and fast delivery. Highly recommended!",
        "Good product but could be better. Overall satisfied.",
        "Amazing features and performance. Worth the price.",
        "Decent product for the price range. No complaints.",
        "Outstanding quality and service. Will buy again.",
        "Good product with minor issues. Still recommend it.",
        "Fantastic experience. Exceeded my expectations.",
        "Average product. Nothing special but does the job.",
        "Excellent build quality and performance. Love it!"
    ]
    
    for i in range(min(max_reviews, 10)):
        reviews.append({
            'review_text': random.choice(review_templates),
            'rating': random.randint(3, 5),
            'reviewer_name': f'Customer{i+1}'
        })
    
    return reviews

def render_search_page():
    st.header("🔍 Search & Update Product")
    
    st.info("This updates products found in the Products database by scraping their URLs from Amazon/Flipkart.")
    
    if 'add_form_visible' not in st.session_state:
        st.session_state.add_form_visible = False
    if 'add_form_name' not in st.session_state:
        st.session_state.add_form_name = ""
    if 'add_form_success' not in st.session_state:
        st.session_state.add_form_success = ""
    
    product_name = st.text_input("Enter product name", placeholder="e.g., iPhone 14, Samsung Galaxy")
    
    col1, col2 = st.columns([3, 1])
    with col2:
        scrape_reviews = st.checkbox("Scrape Reviews", value=True)
        max_reviews = st.number_input("Max Reviews", min_value=5, max_value=50, value=10, key="review_count")
    
    if st.button("🔍 Search & Update", type="primary"):
        if not product_name:
            st.warning("Please enter a product name")
            return
        
        try:
            storage.purge_demo_reviews()
        except Exception as e:
            st.warning(f"Cleanup warning: {e}")
        
        # 1) Load products from CSV
        try:
            products_df = storage.get_products()
        except Exception as e:
            st.error(f"Error loading database: {e}")
            return
        
        if products_df is None or products_df.empty:
            st.error("Products database is empty.")
            st.warning("Please add entries to data/products.csv first.")
            return
        
        # 2) Find matching rows by product_name (case-insensitive)
        if 'product_name' not in products_df.columns:
            st.error("CSV missing column 'product_name'.")
            return
        
        matches = products_df[products_df['product_name'].str.contains(product_name, case=False, na=False)]
        if matches.empty:
            st.error(f"Product '{product_name}' not found in the products database.")
            st.warning("Add the Required Product name with URLs into database.")
            st.session_state.add_form_visible = True
            st.session_state.add_form_name = product_name
            # Do not proceed with update flow when not found
        else:
            # 3) Scrape URLs and update
            st.success(f"✅ Found {len(matches)} entries. Starting update...")
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            scraper = MainScraper()
            results = {}
            
            try:
                total = len(matches)
                for index, (idx, row) in enumerate(matches.iterrows()):
                    site = str(row.get('site', '')).strip().lower()
                    url = row.get('url')
                    p_name = row.get('product_name')
                    
                    if not url or not site:
                        status_text.text(f"Skipping row {idx}: missing URL or site")
                        progress_bar.progress((index + 1) / total)
                        continue
                    
                    status_text.text(f"Scraping {site.upper()}: {p_name}...")
                    scraped = scraper.scrape_specific_product(url, site)
                    
                    if scraped:
                        # Determine the correct product_id to use
                        # If the CSV had a valid ID, prefer that.
                        # Otherwise, use the one generated/returned by the scraper.
                        csv_pid = row.get('product_id')
                        
                        # Check if csv_pid is effectively valid (not NaN, not None, not empty string)
                        is_valid_csv_pid = False
                        if csv_pid is not None:
                            s_pid = str(csv_pid).strip()
                            if s_pid and s_pid.lower() != 'nan':
                                is_valid_csv_pid = True
                                
                        if is_valid_csv_pid:
                            final_pid = csv_pid
                            scraped['product_id'] = final_pid # Ensure consistency
                        else:
                            final_pid = scraped.get('product_id')
    
                        scraped['product_name'] = row.get('product_name')
                        
                        results[f"{site}_{index}"] = scraped
                        
                        if scrape_reviews:
                            status_text.text(f"Scraping reviews for {p_name}...")
                            scraper.scrape_reviews(url, site, max_reviews=int(max_reviews), product_id=final_pid)
                    
                    progress_bar.progress((index + 1) / total)
                
                status_text.text("Update complete!")
                progress_bar.empty()
                
                if not results:
                    st.warning("Scraping finished but no data could be retrieved. Check internet connection or URL validity.")
                else:
                    # Store results in session state
                    st.session_state.search_results = results
                    
            except Exception as e:
                st.error(f"An error occurred during scraping: {str(e)}")
                import traceback
                st.code(traceback.format_exc())
            finally:
                scraper.close()

    # Render Add Product form outside of the search button branch so it persists on submit
    if st.session_state.get('add_form_visible', False):
        st.error(f"Product '{st.session_state.add_form_name}' not found in the products database.")
        st.warning("Add the Required Product name with URLs into database.")
        with st.form(key="add_missing_product_form_persistent", clear_on_submit=False):
            new_name = st.text_input("Product Name", value=st.session_state.add_form_name, key="add_name")
            col_a, col_f = st.columns(2)
            with col_a:
                new_amazon = st.text_input("Amazon URL", placeholder="https://www.amazon.in/...", key="add_amazon_url")
            with col_f:
                new_flipkart = st.text_input("Flipkart URL", placeholder="https://www.flipkart.com/...", key="add_flipkart_url")
            add_btn = st.form_submit_button("Add")
        if add_btn:
            added_any = False
            try:
                if new_name and new_amazon:
                    storage.save_product({
                        'product_name': new_name.strip(),
                        'site': 'amazon',
                        'url': new_amazon.strip()
                    })
                    added_any = True
                if new_name and new_flipkart:
                    storage.save_product({
                        'product_name': new_name.strip(),
                        'site': 'flipkart',
                        'url': new_flipkart.strip()
                    })
                    added_any = True
            except Exception as e:
                st.error(f"Failed to add product to database: {e}")
            else:
                if added_any:
                    st.session_state.add_form_success = f"'{new_name}' has been added to the database successfully. Please refresh the page and search for the product again."
                    st.session_state.add_form_visible = False
                else:
                    st.info("No URLs were provided. Enter at least one valid URL to add the product.")
    
    if st.session_state.get('add_form_success'):
        st.success(st.session_state.add_form_success)

    # 4) Display updated results (from session state)
    if 'search_results' in st.session_state and st.session_state.search_results:
        results = st.session_state.search_results
        st.subheader("📝 Updated Results")
        for key, data in results.items():
            site = data.get('site', 'unknown')
            expander_label = f"🏪 {site.upper()} - {data.get('product_name')}"
            with st.expander(expander_label, expanded=True):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    price = data.get('price') or data.get('current_price')
                    if price is not None:
                        st.metric("Price", format_inr(price))
                    else:
                        st.metric("Price", "₹N/A")
                
                with col2:
                    rating = data.get('rating')
                    if rating is not None:
                        st.metric("Rating", f"{rating} ⭐")
                    else:
                        st.metric("Rating", "N/A")
                
                with col3:
                    reviews = data.get('reviews_count')
                    if reviews is not None:
                        st.metric("Reviews", f"{reviews:,}")
                    else:
                        st.metric("Reviews", "N/A")
                
                st.markdown(f"**Availability:** {data.get('availability', 'Unknown')}")
                
                if data.get('url'):
                    st.link_button(f"🛒 View on {site.upper()}", data['url'], use_container_width=True)
                
                # Clean Reviews Button
                if st.button("Clean Reviews", key=f"clean_{key}"):
                    product_id = data.get('product_id')
                    if product_id:
                        with st.spinner("Cleaning reviews..."):
                            success = clean_reviews(product_id)
                            if success:
                                st.success(f"Reviews cleaned for {product_id}! Saved to cleaned_reviews.csv")
                                # Set flag for this specific product to show sentiment button
                                st.session_state[f"reviews_cleaned_{key}"] = True
                            else:
                                st.warning("Cleaning failed or no valid reviews found.")
                    else:
                        st.error("Product ID not found for this item.")
                
                # Run Sentiment Analysis Button (only appears after cleaning)
                if st.session_state.get(f"reviews_cleaned_{key}"):
                    if st.button("Run Sentiment Analysis", key=f"sentiment_{key}"):
                        product_id = data.get('product_id')
                        if product_id:
                            with st.spinner("Running sentiment analysis..."):
                                try:
                                    analyzer = SentimentAnalyzer()
                                    analyzer.analyze_reviews_for_product(product_id)
                                    st.success("Sentiment analysis completed")
                                except Exception as e:
                                    st.error(f"Sentiment analysis failed: {e}")
                        else:
                            st.error("Product ID not found for this item.")
