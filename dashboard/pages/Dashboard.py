"""
Dashboard View Page for ShopSage Dashboard
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sys
import os
from datetime import datetime, timedelta

# Add parent directories to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from data.storage import storage
from nlp.sentiment import SentimentAnalyzer
from forecast.forecasting import PriceForecaster

def render_dashboard_page():
    st.header("📊 Product Dashboard")
    
    try:
        products_df = storage.get_products()
        product_options = []
        if products_df is not None and not products_df.empty and 'product_name' in products_df.columns:
            product_options = sorted(products_df['product_name'].dropna().astype(str).unique().tolist())
        
        col_p, col_s = st.columns([3, 1])
        with col_p:
            selected_product = st.selectbox("Type Product Name", options=product_options, index=None, placeholder="Type Product Name")
        with col_s:
            site_options = []
            if selected_product:
                subset = products_df[products_df['product_name'].astype(str) == selected_product]
                if not subset.empty and 'site' in subset.columns:
                    site_options = sorted(subset['site'].dropna().astype(str).str.lower().unique().tolist())
            if not site_options:
                site_options = ['amazon', 'flipkart']
            selected_site = st.selectbox("Site", options=site_options, index=None, placeholder="Choose site")
        
        if selected_product and selected_site:
            filtered_df = products_df[
                (products_df['product_name'].astype(str).str.lower() == selected_product.lower()) &
                (products_df['site'].astype(str).str.lower() == selected_site.lower())
            ]
            if filtered_df.empty:
                filtered_df = products_df[
                    products_df['product_name'].astype(str).str.contains(selected_product, case=False, na=False) &
                    (products_df['site'].astype(str).str.lower() == selected_site.lower())
                ]
            
            if not filtered_df.empty:
                tab1, tab2, tab3, tab4 = st.tabs(["Overview", "Sentiment", "Price Trend", "Forecast"])
                
                row = filtered_df.iloc[0]
                
                with tab1:
                    st.subheader(f"Product Overview - {selected_product}")
                    
                    col1, col2 = st.columns([2, 1])
                    with col1:
                        st.markdown(f"### {row.get('title', selected_product)}")
                        st.markdown(f"<div style='font-size:1.15rem; margin:0.35rem 0;'><b>Site:</b> {str(row.get('site','')).upper()}</div>", unsafe_allow_html=True)
                        price_val = row.get('current_price')
                        if pd.isna(price_val) or price_val is None:
                            price_val = row.get('price')
                        st.markdown(f"<div style='font-size:1.15rem; margin:0.35rem 0;'><b>Price:</b> ₹{price_val if pd.notna(price_val) else 'N/A'}</div>", unsafe_allow_html=True)
                        st.markdown(f"<div style='font-size:1.15rem; margin:0.35rem 0;'><b>Rating:</b> {row.get('rating', 'N/A')}</div>", unsafe_allow_html=True)
                        st.markdown(f"<div style='font-size:1.15rem; margin:0.35rem 0;'><b>Availability:</b> {row.get('availability', 'N/A')}</div>", unsafe_allow_html=True)
                    with col2:
                        if (row.get('current_price') or row.get('price')) and row.get('rating'):
                            rating = row['rating']
                            st.metric("Rating", f"{rating}/5")
                            try:
                                st.progress(float(rating) / 5.0)
                            except:
                                pass
                
                with tab2:
                    st.subheader(f"Sentiment Analysis - {selected_product}")
                    analyzer = SentimentAnalyzer()
                    pid = row.get('product_id')
                    site_name = row.get('site')
                    if pid and site_name:
                        summary = analyzer.get_sentiment_summary(pid, site_name)
                    else:
                        summary = None
                    if summary:
                        total = summary.get('total_reviews', 0) or 0
                        pos = summary.get('positive', 0) or 0
                        neg = summary.get('negative', 0) or 0
                        neu = summary.get('neutral', 0) or 0
                        pos_pct = summary.get('positive_pct', (pos/total*100) if total else 0.0)
                        neg_pct = summary.get('negative_pct', (neg/total*100) if total else 0.0)
                        neu_pct = summary.get('neutral_pct', (neu/total*100) if total else 0.0)
                        avg_score = summary.get('avg_sentiment_score', 0.0) or 0.0
                        c1, c2 = st.columns(2)
                        with c1:
                            st.metric("Positive Reviews", f"{pos_pct:.1f}%")
                            st.metric("Negative Reviews", f"{neg_pct:.1f}%")
                        with c2:
                            st.metric("Neutral Reviews", f"{neu_pct:.1f}%")
                            st.metric("Avg Sentiment Score", f"{avg_score:.3f}")
                        sentiment_data = pd.DataFrame({'Sentiment':['Positive','Negative','Neutral'],'Count':[pos,neg,neu]})
                        fig = px.pie(sentiment_data, values='Count', names='Sentiment', title=f"Sentiment Distribution")
                        st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.info("No sentiment data available. Run 'Search & Update' and sentiment analysis.")
                
                with tab3:
                    st.subheader(f"Price Trend - {selected_product}")
                    pid = row.get('product_id')
                    site_name = row.get('site')
                    hist = storage.get_price_history(pid, site_name, days=60) if pid and site_name else pd.DataFrame()
                    if hist is not None and not hist.empty:
                        hist = hist.sort_values('date')
                        fig = px.line(hist, x='date', y='price', title=f"Price History")
                        st.plotly_chart(fig, use_container_width=True)
                        try:
                            prices_all = hist['price'].dropna().astype(float)
                            k1, k2, k3 = st.columns(3)
                            with k1:
                                st.metric("Lowest Price", f"₹{prices_all.min():.2f}")
                            with k2:
                                st.metric("Highest Price", f"₹{prices_all.max():.2f}")
                            with k3:
                                st.metric("Average Price", f"₹{prices_all.mean():.2f}")
                        except:
                            pass
                    else:
                        st.info("No price history available. Use 'Search & Update' to save price history.")
                
                with tab4:
                    st.subheader(f"Price Forecast - {selected_product}")
                    forecaster = PriceForecaster()
                    pid = row.get('product_id')
                    site_name = row.get('site')
                    res = forecaster.forecast_product_price(pid, site_name, forecast_days=30, method='prophet') if pid and site_name else None
                    if res:
                        st.metric("Current Price", f"₹{res['current_price']:.2f}")
                        st.metric("Forecasted Price (30 days)", f"₹{res['forecasted_next_price']:.2f}")
                        delta_val = res['price_change']
                        delta_pct = res['price_change_pct']
                        st.metric("Expected Change", f"₹{delta_val:.2f}", delta=f"{delta_pct:.2f}%")
                        st.info(res.get('recommendation', ''))
                        hist = res.get('historical_data')
                        fc = res.get('forecast_data')
                        if hist is not None and fc is not None:
                            fig = go.Figure()
                            fig.add_trace(go.Scatter(x=hist['date'], y=hist['price'], mode='lines', name='Historical'))
                            if 'forecast_price' in fc:
                                fig.add_trace(go.Scatter(x=fc['date'], y=fc['forecast_price'], mode='lines', name='Forecast', line=dict(dash='dash')))
                            fig.update_layout(title=f"Price Forecast (30 days)", xaxis_title="Date", yaxis_title="Price (₹)", hovermode='x unified')
                            st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.info("No forecast available. Ensure price history exists for this product.")
            else:
                st.info("No matching data found for selected product and site.")
        else:
            st.info("Select a product and site to view its dashboard.")
    
    except FileNotFoundError:
        st.warning("No data file found yet. Use Search & Update to add products.")
    except Exception as e:
        st.error(f"Error loading data: {str(e)}")
