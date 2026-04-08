"""
History Page for ShopSage Dashboard
"""

import streamlit as st
import pandas as pd
from datetime import datetime

def render_history_page():
    st.header("📜 Search History")
    
    try:
        products_df = pd.read_csv('data/products.csv')
        
        if not products_df.empty:
            st.dataframe(products_df[['product_name', 'site', 'title', 'current_price', 
                                     'rating', 'reviews_count', 'availability', 'updated_at']], 
                        use_container_width=True)
            
            # Download button
            csv = products_df.to_csv(index=False)
            st.download_button(
                label="📥 Download CSV",
                data=csv,
                file_name=f"shopsage_data_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv"
            )
        else:
            st.info("No history available")
    except:
        st.warning("No data file found")
