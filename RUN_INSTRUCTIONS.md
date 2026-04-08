# 🚀 How to Run ShopSage Dashboard

## Quick Start (Easiest Methods)

### Method 1: Double-click the Start Script ⭐ RECOMMENDED
**On Windows:**
- Double-click `START_DASHBOARD.bat`

**On PowerShell:**
- Right-click `START_DASHBOARD.ps1` → "Run with PowerShell"

### Method 2: Using Python Module (Always Works)
```bash
python -m streamlit run dashboard/app.py
```

### Method 3: Command Line (If Streamlit is in PATH)
```bash
streamlit run dashboard/app.py
```

## After Running

1. **Wait for "You can now view your Streamlit app" message**
2. **Click the provided URL** or go to `http://localhost:8501`
3. **Browse the dashboard** and start searching products!

## Troubleshooting

### Issue: "streamlit: command not found"
**Solution**: Use Method 2 or 3 above

### Issue: Port 8501 already in use
**Solution**: Streamlit will auto-select another port (8502, 8503, etc.)

### Issue: Module import errors
**Solution**: Make sure you're running from the project root directory

## Tips

- **First time**: Dashboard might be empty until you search for products
- **Search**: Go to "Search Product" page to start
- **Data**: All data saved in `data/` folder as CSV files
- **Stop**: Press Ctrl+C in terminal to stop the server

---

**Happy Shopping! 🛍️**

