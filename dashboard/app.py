"""
ShopSage Dashboard
Main Streamlit application for product price tracking and analysis
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import sys
import os
import urllib.parse

# Add parent directories to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import page modules
from pages.Home import render_home_page
from pages.Search import render_search_page
from pages.Compare import render_compare_page
from pages.Dashboard import render_dashboard_page
from pages.History import render_history_page

# Page configuration
st.set_page_config(
    page_title="ShopSage - Intelligent E-commerce Buyer Assistant",
    page_icon="🛍️",
    layout="wide"
)

# URL routing functions
def get_page_from_url():
    """Extract page from URL query parameters"""
    query_params = st.query_params
    return query_params.get("page", "home")

def update_url(page):
    """Update URL with page parameter"""
    st.query_params.page = page

def render_navigation():
    """Render navigation with URL updates"""
    # Get current page from URL
    current_page = get_page_from_url()
    
    # Define page mapping
    page_mapping = {
        "home": "Home",
        "search": "Search Product", 
        "compare": "Compare Products",
        "dashboard": "View Dashboard",
        "history": "History"
    }
    
    # Sidebar navigation
    with st.sidebar:
        st.header("🔍 Navigation")
        
        # Create navigation buttons
        if st.button("🏠 Home", use_container_width=True):
            update_url("home")
            st.rerun()
            
        if st.button("🔍 Search Product", use_container_width=True):
            update_url("search")
            st.rerun()
            
        if st.button("🆚 Compare Products", use_container_width=True):
            update_url("compare")
            st.rerun()
            
        if st.button("📊 View Dashboard", use_container_width=True):
            update_url("dashboard")
            st.rerun()
            
        if st.button("📜 History", use_container_width=True):
            update_url("history")
            st.rerun()
        
        st.markdown("---")
        st.header("📊 Quick Stats")
        
        # Load data for stats
        try:
            products_df = pd.read_csv('data/products.csv')
            total_products = len(products_df)
            st.metric("Total Products Tracked", total_products)
            
            if not products_df.empty:
                avg_price = products_df['current_price'].mean()
                st.metric("Average Price", f"₹{avg_price:.2f}")
        except:
            st.info("No data available yet")

# Main title
st.title("🛍️ ShopSage - Intelligent E-commerce Buyer Assistant")
st.markdown("---")

# Render navigation
render_navigation()

# Get current page and render appropriate content
current_page = get_page_from_url()

# Route to appropriate page based on URL
if current_page == "home":
    render_home_page()
elif current_page == "search":
    render_search_page()
elif current_page == "compare":
    render_compare_page()
elif current_page == "dashboard":
    render_dashboard_page()
elif current_page == "history":
    render_history_page()
else:
    # Default to home page
    render_home_page()

