"""
Compare Products Page for ShopSage Dashboard
"""

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import sys
import os

# Add parent directories to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# Import data storage
from data.storage import storage

# Import comparison engine with error handling
try:
    from scrapers.comparison_engine import ComparisonEngine
except ImportError as e:
    st.error(f"Failed to import ComparisonEngine: {e}")
    # Define a dummy class to prevent further errors if import fails
    class ComparisonEngine:
        def compare_products(self, name): return None

def format_inr(number):
    """Format number as INR currency"""
    try:
        s, *d = str(number).partition(".")
        r = ",".join([s[x-2:x] for x in range(-3, -len(s), -2)][::-1] + [s[-3:]])
        return "".join([r] + d)
    except:
        return str(number)

def get_product_options():
    """Get list of available products for autocomplete"""
    try:
        df = storage.get_products()
        if df.empty:
            return []
        
        # Extract unique product names, removing _a/_f suffixes
        raw_names = df['product_name'].unique().tolist()
        clean_names = set()
        for name in raw_names:
            if not isinstance(name, str):
                continue
            # Remove _a or _f suffix if present (common pattern in this project)
            if name.endswith('_a') or name.endswith('_f'):
                base_name = name[:-2]
                clean_names.add(base_name)
            else:
                clean_names.add(name)
        
        return sorted(list(clean_names))
    except Exception:
        return []

def render_compare_page():
    st.header("🆚 Compare Products")
    
    # Get available products for autocomplete
    product_options = get_product_options()
    
    if not product_options:
        st.warning("No products found in database. Please add products in the Search & Update page.")
        # Fallback to text input if no products
        product_name = st.text_input("Enter product name to compare", placeholder="e.g., iPhone 14")
    else:
        # Autocomplete/Selectbox
        product_name = st.selectbox(
            "Select product to compare",
            options=product_options,
            index=None,
            placeholder="Type to search..."
        )
    
    if st.button("Compare", type="primary"):
        if product_name:
            with st.spinner("Comparing products across sites..."):
                try:
                    # Initialize engine and compare
                    engine = ComparisonEngine()
                    comparison = engine.compare_products(product_name)
                    
                    if comparison:
                        # Display comparison
                        st.success("Comparison complete!")
                        
                        # Create comparison table
                        sites_data = []
                        for site, data in comparison['sites'].items():
                            sites_data.append({
                                'Site': site.upper(),
                                'Price': f"₹{data.get('current_price', 'N/A')}",
                                'Rating': data.get('rating', 'N/A'),
                                'Reviews': data.get('reviews_count', 'N/A'),
                                'Availability': data.get('availability', 'N/A')
                            })
                        
                        comparison_df = pd.DataFrame(sites_data)
                        st.dataframe(comparison_df, width='stretch')
                        
                        # Show recommendations
                        if comparison.get('overall_recommendation'):
                            st.subheader("💡 Recommendations")
                            for rec in comparison['overall_recommendation']:
                                st.success(rec)
                        
                        # Price comparison chart
                        if len(comparison['sites']) > 1:
                            prices_data = []
                            for site, data in comparison['sites'].items():
                                if data.get('current_price'):
                                    prices_data.append({
                                        'Site': site.upper(),
                                        'Price': data['current_price']
                                    })
                            
                            if prices_data:
                                prices_df = pd.DataFrame(prices_data)
                                fig, ax = plt.subplots(figsize=(6, 3.2))
                                x_positions = list(range(len(prices_df)))
                                bar_colors = ['#4C78A8' for _ in x_positions]
                                bars = ax.bar(x_positions, prices_df['Price'].values, color=bar_colors)
                                ax.set_title("Price Comparison")
                                ax.set_xlabel("Site")
                                ax.set_ylabel("Price (₹)")
                                ax.set_xticks(x_positions)
                                ax.set_xticklabels(prices_df['Site'].tolist())
                                ax.margins(y=0.15)
                                for idx, bar in enumerate(bars):
                                    height = bar.get_height()
                                    ax.text(bar.get_x() + bar.get_width()/2, height, f"₹{format_inr(int(height))}", 
                                            ha='center', va='bottom')
                                st.pyplot(fig, use_container_width=False)
                                
                        # Show sentiment and forecast details
                        st.subheader("Detailed Analysis")

                        site_metrics = {}
                        for site_key, site_data in comparison['sites'].items():
                            sentiment = site_data.get('sentiment')
                            price_val = site_data.get('current_price')
                            if sentiment and price_val is not None:
                                try:
                                    price_float = float(price_val)
                                except (TypeError, ValueError):
                                    continue
                                site_metrics[site_key.lower()] = {
                                    'price': price_float,
                                    'positive_pct': sentiment.get('positive_pct', 0.0)
                                }

                        tabs = st.tabs([s.upper() for s in comparison['sites'].keys()])
                        for i, (site, data) in enumerate(comparison['sites'].items()):
                            with tabs[i]:
                                col1, col2 = st.columns(2)
                                with col1:
                                    st.markdown("### Sentiment")
                                    sentiment = data.get('sentiment')
                                    if sentiment:
                                        avg_score = sentiment.get('avg_sentiment_score', 0.0)
                                        pos_pct = sentiment.get('positive_pct', 0.0)
                                        neg_pct = sentiment.get('negative_pct', 0.0)

                                        if avg_score > 0.30:
                                            overall_label = "Very Positive"
                                        elif avg_score > 0.10:
                                            overall_label = "Positive"
                                        elif avg_score > -0.10:
                                            overall_label = "Mixed"
                                        else:
                                            overall_label = "Negative"

                                        st.metric("Customer Sentiment", f"{pos_pct:.1f}% Positive Reviews")
                                        st.progress(min(max(pos_pct / 100, 0.0), 1.0))
                                        st.caption(f"Overall: {overall_label}")
                                        st.caption(f"Negative Reviews: {neg_pct:.1f}%")
                                    else:
                                        st.info("No sentiment data available. Run 'Sentiment Analysis' in Search page.")
                                
                                with col2:
                                    st.markdown("### Price Forecast")
                                    if data.get('forecast'):
                                        f_price = data['forecast'].get('forecasted_next_price', 0)
                                        rec = data['forecast'].get('recommendation', 'N/A')
                                        st.metric("Forecasted Price (30 Days)", f"₹{format_inr(int(f_price))}")
                                        st.info(rec)
                                    else:
                                        st.info("No forecast data available. Need more price history.")
                                
                                if data.get('review_summary'):
                                    st.markdown("### Review Summary")
                                    st.write(data['review_summary'])
                        
                        insight_message = None
                        amazon_metrics = site_metrics.get('amazon')
                        flipkart_metrics = site_metrics.get('flipkart')
                        if amazon_metrics and flipkart_metrics:
                            price_a = amazon_metrics['price']
                            pos_a = amazon_metrics['positive_pct']
                            price_f = flipkart_metrics['price']
                            pos_f = flipkart_metrics['positive_pct']
                            if price_a > 0 and price_f > 0:
                                price_diff_pct = abs(price_a - price_f) / min(price_a, price_f) * 100
                                sentiment_diff = abs(pos_a - pos_f)
                                if price_diff_pct < 2:
                                    if pos_a > pos_f:
                                        insight_message = "Both platforms have similar pricing, but Amazon shows more positive customer feedback."
                                    elif pos_f > pos_a:
                                        insight_message = "Both platforms have similar pricing, but Flipkart shows more positive customer feedback."
                                    else:
                                        insight_message = "Both platforms have similar pricing and customer feedback; you can choose either with confidence."
                                else:
                                    if sentiment_diff <= 5:
                                        if price_a < price_f:
                                            insight_message = "Customer feedback is similar on both platforms, but Amazon offers a better price."
                                        elif price_f < price_a:
                                            insight_message = "Customer feedback is similar on both platforms, but Flipkart offers a better price."
                                    else:
                                        if price_a < price_f:
                                            if pos_a >= pos_f:
                                                insight_message = "Amazon offers a lower price and also shows better customer feedback, making it the better purchase option."
                                            else:
                                                insight_message = "Amazon offers a lower price, but Flipkart has better customer feedback. Choose based on budget or reliability preference."
                                        elif price_f < price_a:
                                            if pos_f >= pos_a:
                                                insight_message = "Flipkart offers a lower price and also shows better customer feedback, making it the better purchase option."
                                            else:
                                                insight_message = "Flipkart offers a lower price, but Amazon has better customer feedback. Choose based on budget or reliability preference."
                                        else:
                                            if pos_a > pos_f:
                                                insight_message = "Both platforms have the same price, but Amazon shows more positive customer feedback."
                                            elif pos_f > pos_a:
                                                insight_message = "Both platforms have the same price, but Flipkart shows more positive customer feedback."
                                            else:
                                                insight_message = "Both platforms have the same price and similar customer feedback."
                        elif amazon_metrics or flipkart_metrics:
                            single_site = "Amazon" if amazon_metrics else "Flipkart"
                            insight_message = f"Only {single_site} has complete data for this product. Compare with other platforms for a fuller view when available."

                        if insight_message:
                            st.markdown("## Final ShopSage Insight")
                            st.markdown(
                                f"""
                                <div style="
                                    margin-top: 0.5rem;
                                    padding: 1.1rem 1.3rem;
                                    border-radius: 0.85rem;
                                    background-color: rgba(255, 255, 255, 0.96);
                                    border: 1px solid rgba(148, 163, 184, 0.9);
                                    color: #0f172a;
                                ">
                                    <span style="font-size: 1.05rem;">💡 <strong>ShopSage Insight:</strong> {insight_message}</span>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )

                    else:
                        st.warning("No products found for comparison")
                
                except Exception as e:
                    st.error(f"Error: {str(e)}")
                    # Print stack trace for debugging
                    import traceback
                    st.code(traceback.format_exc())
        else:
            st.warning("Please select a product")
