"""
Home Page for ShopSage Dashboard
"""

import streamlit as st

def render_home_page():
    st.header("Welcome to ShopSage!")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        ### 🔍 Smart Search
        Search for products across multiple e-commerce platforms
        """)
    
    with col2:
        st.markdown("""
        ### ⭐ Sentiment Analysis
        Analyze customer reviews for informed decisions 
        """)
    
    with col3:
        st.markdown("""
        ### 📊 Price Tracking
        Track historical prices and predict future trends
        """)
    
    st.markdown("---")
    st.markdown("""
    ## How It Works
    
    1. **Search Product**: Enter a product name to search across Amazon and Flipkart and fetch reviews.
    2. **Compare**: Compare prices, ratings, and reviews across both the sites.
    3. **Analyze**: Get sentiment analysis of customer reviews.
    4. **Decide**: Make informed purchase decisions using ShopSage insights.
    
    ### Features
    - 🎯 Real-time price scraping
    - 📈 Historical price tracking
    - 🤖 Price prediction using ML
    - 💬 Sentiment analysis of reviews
    - 📝 Review summarization
    - 🆚 Multi-site product comparison
    """)
