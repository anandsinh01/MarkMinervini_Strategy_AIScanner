# Quick Start Guide - Minervini Stock Scanner

## 📋 Prerequisites Checklist

Before you begin, ensure you have:
- ✅ Python 3.8 or higher installed
- ✅ Internet connection (for downloading packages and stock data)
- ✅ Terminal/Command Prompt access
- ✅ A code editor (optional, but recommended)

## 🚀 Installation Steps

### Step 1: Create a Project Directory

```bash
# Create and navigate to project folder
mkdir minervini-scanner
cd minervini-scanner
```

### Step 2: Save the Files

Save these three files in your project directory:
1. `minervini_scanner.py` - Main Streamlit application
2. `requirements.txt` - Python dependencies
3. `test_scanner.py` - Test script (optional)

### Step 3: Install Dependencies

```bash
# Install required packages
pip install -r requirements.txt

# Or install individually:
pip install streamlit pandas yfinance numpy
```

### Step 4: Run the Application

```bash
# Start the Streamlit app
streamlit run minervini_scanner.py
```

The app will automatically open in your browser at `http://localhost:8501`

## 🎯 First-Time Usage

### 1. Select Your Stock Universe
In the sidebar, you can choose:
- **Custom List**: Enter tickers like `AAPL, MSFT, GOOGL, NVDA, TSLA`
- **Pre-defined Lists**: S&P 500, NASDAQ 100, or Dow Jones samples

### 2. Set Filters
- Adjust the "Minimum Score" slider (0-10)
- Stocks below this threshold won't be shown

### 3. Run Your First Scan
- Click the blue "🔍 Scan Stocks" button
- Wait for the progress bar to complete
- View results in the interactive table

### 4. Analyze Results
The table shows:
- **Score Column**: Color-coded 0-10 (red = weak, cyan = strong)
- **Criteria Columns (C1-C10)**: ✓ = met, ✗ = not met
- **Stats**: Price, RP, distance from 52-week high/low

### 5. Export Data
- Click "📥 Download CSV" to save results
- Open in Excel, Google Sheets, or other tools

## 🔧 Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'streamlit'"
**Solution:**
```bash
pip install streamlit
```

### Issue: "No module named 'yfinance'"
**Solution:**
```bash
pip install yfinance
```

### Issue: App won't start
**Solution:**
```bash
# Try upgrading pip first
pip install --upgrade pip

# Then reinstall dependencies
pip install -r requirements.txt --upgrade
```

### Issue: Scan is very slow
**Solutions:**
1. Reduce number of stocks (scan 10-20 at a time)
2. Check internet connection
3. Try again during off-peak hours (Yahoo Finance API limits)

### Issue: "No data available for ticker"
**Solutions:**
1. Verify ticker symbol is correct (e.g., "AAPL" not "APPLE")
2. Stock may be delisted or have insufficient history
3. Try a different ticker

## 📊 Example Stock Lists

### Tech Giants
```
AAPL, MSFT, GOOGL, AMZN, META, NVDA, TSLA, NFLX
```

### Growth Tech
```
NVDA, AMD, AVGO, PLTR, SNOW, CRWD, NET, ZS, DDOG, PANW
```

### Blue Chips
```
AAPL, MSFT, JNJ, JPM, V, WMT, PG, UNH, HD, DIS
```

### Semiconductor Stocks
```
NVDA, AMD, INTC, TSM, AVGO, QCOM, MU, KLAC, LRCX, AMAT
```

## 💡 Tips for Best Results

### 1. Regular Scanning
- Scan weekly to identify new opportunities
- Track score changes over time
- Focus on stocks that maintain high scores

### 2. Use Appropriate Lists
- Start with quality over quantity (10-20 stocks)
- Focus on liquid stocks with good volume
- Avoid penny stocks and low-volume names

### 3. Combine with Other Analysis
- Use scanner as a starting point, not final decision
- Research fundamentals of high-scoring stocks
- Check earnings dates and news
- Verify technical setups on charts

### 4. Score Interpretation
- **Score 10/10**: Strong trend, all criteria met (rare)
- **Score 8-9**: Very strong candidate, minor weakness
- **Score 6-7**: Moderate strength, building momentum
- **Score 0-5**: Weak trend, needs improvement

### 5. Relative Performance Note
⚠️ The RP (Relative Performance) calculation is simplified:
- Compares 1-year return vs SPY
- Approximates percentile ranking
- Production systems would rank against entire index
- Use as general indicator, not precise metric

## 🎨 Understanding the Color Scale

| Score | Color | Meaning | Action |
|-------|-------|---------|--------|
| 0-1 | Dark/Bright Red | Very Weak | Avoid |
| 2-3 | Red-Orange | Weak | Watch |
| 4-5 | Orange | Moderate | Cautious |
| 6 | Yellow-Orange | Building | Research |
| 7 | Powder Blue | Strong | Consider |
| 8 | Medium Blue | Very Strong | Good candidate |
| 9 | Bright Blue | Excellent | Top tier |
| 10 | Neon Cyan | Perfect | Elite (rare) |

## 📈 Advanced Features

### Custom Ticker Lists
Edit the code to add your own watchlists:

```python
predefined_lists = {
    "My Watchlist": ["TICKER1", "TICKER2", "TICKER3"],
    "Energy Stocks": ["XOM", "CVX", "COP", "SLB"],
    ...
}
```

### Adjust Scanning Speed
Modify concurrent workers (default is 5):

```python
scan_stocks(tickers, max_workers=10)  # Faster, more API calls
scan_stocks(tickers, max_workers=3)   # Slower, more conservative
```

### Change RP Threshold
Default is 70, but you can customize:

```python
'c1_rp_above_70': rp is not None and rp > 80,  # More strict
'c1_rp_above_70': rp is not None and rp > 60,  # Less strict
```

## 🔒 Important Disclaimers

### Data Source
- Uses Yahoo Finance free API (yfinance)
- Data may be delayed 15-20 minutes
- Not guaranteed to be accurate
- Not suitable for real-time trading

### Investment Disclaimer
⚠️ **READ CAREFULLY:**
- This tool is for educational purposes only
- NOT financial advice
- NOT a recommendation to buy/sell securities
- Past performance ≠ future results
- Always do your own research
- Consult licensed financial advisors
- Never invest money you can't afford to lose

### Liability
- No guarantee of accuracy
- No liability for losses
- Use at your own risk
- Verify all data independently

## 📚 Learning Resources

### Books
- "Trade Like a Stock Market Wizard" by Mark Minervini
- "Think & Trade Like a Champion" by Mark Minervini
- "Momentum Masters" by Mark Minervini et al.

### Websites
- [Mark Minervini's Official Site](https://www.minervini.com/)
- [Yahoo Finance](https://finance.yahoo.com/)
- [Investopedia - Technical Analysis](https://www.investopedia.com/technical-analysis-4689657)

## 🆘 Getting Help

### Common Questions

**Q: How often should I scan?**
A: Weekly scans are good for swing trading, daily for active trading.

**Q: What's a good minimum score?**
A: Start with 7+ for quality candidates, 8+ for stricter screening.

**Q: Can I scan all S&P 500 stocks?**
A: Yes, but it will take 10-15 minutes. Start smaller.

**Q: Is the RP calculation accurate?**
A: It's simplified. Professional systems use more complex rankings.

**Q: Can I use this for day trading?**
A: No, this is for swing/position trading (days to months).

### Need More Help?
- Check Yahoo Finance status: https://finance.yahoo.com
- Verify Python installation: `python --version`
- Verify pip installation: `pip --version`
- Read error messages carefully
- Search error messages online

## ✅ Final Checklist

Before your first scan:
- [ ] Python 3.8+ installed
- [ ] All dependencies installed (`pip list` to verify)
- [ ] Streamlit app starts without errors
- [ ] Internet connection active
- [ ] Ticker symbols verified
- [ ] Understanding of disclaimers

## 🎉 You're Ready!

Run your first scan:
```bash
streamlit run minervini_scanner.py
```

Happy scanning! 📈
