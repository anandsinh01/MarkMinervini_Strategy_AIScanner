# Minervini Trend Template Stock Scanner

<img src="docs/images/screenshot_1.png" width="100%" alt="Scanner Settings and Criteria">
<img src="docs/images/screenshot_2.png" width="100%" alt="Scanner Results Table">

A Streamlit web application that scans stocks based on Mark Minervini's Trend Template criteria - a proven methodology for identifying market-leading stocks in strong uptrends.

## Features

- ✅ **10 Criteria Evaluation**: Automatically checks all 10 Minervini Trend Template conditions
- 🎨 **Color-Coded Scoring**: Visual color scale from 0-10 criteria met
- 📊 **Batch Scanning**: Scan multiple stocks concurrently for faster results
- 🔍 **Flexible Filters**: Filter results by minimum score threshold
- 📥 **Export Results**: Download scan results as CSV for further analysis
- 📈 **Real-Time Data**: Uses Yahoo Finance for up-to-date market data

## The 10 Minervini Criteria

1. **Relative Performance > 70**: Stock outperforming the market (vs SPY)
2. **Price > SMA 50**: Current price above 50-day moving average
3. **Price > SMA 150**: Current price above 150-day moving average
4. **Price > SMA 200**: Current price above 200-day moving average
5. **SMA 50 > SMA 150**: 50-day MA above 150-day MA
6. **SMA 50 > SMA 200**: 50-day MA above 200-day MA
7. **SMA 150 > SMA 200**: 150-day MA above 200-day MA
8. **Price 30% Above 52W Low**: Current price at least 30% above 52-week low
9. **Price Within 25% of 52W High**: Current price within 25% of 52-week high
10. **SMA 200 Rising**: 200-day MA higher than 30 days ago

## Installation

### Prerequisites
- Python 3.8 or higher
- pip (Python package installer)

### Setup Steps

1. **Install required packages:**
```bash
pip install -r requirements.txt
```

2. **Run the application:**
```bash
streamlit run src/minervini_scanner.py
```

3. **Access the app:**
The application will automatically open in your default browser at `http://localhost:8501`

## Project Structure

- `src/`: Core Streamlit application and background services.
- `tests/`: Automated tests and diagnostic scripts.
- `scripts/`: Manual utility scripts to control the background scanner and view results.
- `docs/`: Additional documentation (e.g., AUTOMATED_SCANNER_README.md).
- `data/`: SQLite databases containing alert history.
- `logs/`: Diagnostic logs and historical records.

## Usage Guide

### 1. Select Stock Universe
In the sidebar, choose from:
- **Custom List**: Enter your own comma-separated ticker symbols
- **S&P 500**: Pre-defined list of major S&P 500 stocks (sample)
- **NASDAQ 100**: Pre-defined list of NASDAQ 100 stocks (sample)
- **Dow Jones**: Pre-defined list of Dow Jones stocks (sample)

### 2. Set Filters
- **Minimum Score**: Only show stocks that meet at least X criteria (0-10)

### 3. Run Scan
- Click the "🔍 Scan Stocks" button
- Wait for the scan to complete (progress bar shown)
- View results in the interactive table

### 4. Analyze Results
The results table shows:
- **Score**: Total criteria met (0-10) with color coding
- **Price**: Current stock price
- **RP**: Relative performance percentile
- **% from High/Low**: Distance from 52-week high/low
- **C1-C10**: Individual criteria status (✓ or ✗)

### 5. Export Data
Click "📥 Download CSV" to export results for further analysis

## Color Scale

The scanner uses a distinctive color scale to quickly identify stock strength:

- 🔴 **Red (0-3)**: Weak - Few criteria met
- 🟠 **Orange (4-6)**: Moderate - Some criteria met
- 🔵 **Blue (7-9)**: Strong - Most criteria met
- 🟦 **Cyan (10)**: Excellent - All criteria met

## Performance Tips

1. **Scan Time**: Scanning 10 stocks takes ~10-20 seconds, 100 stocks takes ~2-3 minutes
2. **Concurrent Processing**: The app uses multi-threading (5 workers by default) for faster scanning
3. **Data Limitations**: Free Yahoo Finance API may have rate limits for very large scans
4. **Custom Lists**: For best performance, scan 10-50 stocks at a time

## Example Scans

### High-Quality Growth Stocks
```
AAPL, MSFT, GOOGL, NVDA, META, AMZN, TSLA, AMD, AVGO, CRM
```

### Popular Tech Stocks
```
AAPL, MSFT, GOOGL, AMZN, NVDA, META, NFLX, ADBE, CSCO, INTC
```

### Momentum Stocks
```
TSLA, NVDA, AMD, PLTR, SNOW, CRWD, NET, DDOG, ZS, PANW
```

## Important Notes

### Relative Performance Calculation
The RP (Relative Performance) metric is simplified in this implementation:
- Compares 1-year return vs SPY
- In production systems, you would rank against all stocks in the index
- Values are approximated using a normal distribution model

### Data Accuracy
- Uses Yahoo Finance free API (yfinance library)
- Data is delayed by 15-20 minutes for most exchanges
- Not suitable for real-time trading decisions
- Always verify data with your broker

### Disclaimer
⚠️ **This tool is for educational and research purposes only**
- Not financial advice
- Not a recommendation to buy or sell securities
- Past performance does not guarantee future results
- Always do your own research and consult with financial professionals

## Troubleshooting

### Common Issues

**"No data available for ticker"**
- Check if ticker symbol is correct
- Some stocks may not have enough historical data
- Try a different ticker

**"Scan is very slow"**
- Reduce number of stocks being scanned
- Check your internet connection
- Yahoo Finance API may be experiencing issues

**"Module not found" errors**
- Make sure all requirements are installed: `pip install -r requirements.txt`
- Try upgrading pip: `pip install --upgrade pip`

## Advanced Customization

### Modify Stock Lists
Edit the `predefined_lists` dictionary in the code to add your own curated lists:

```python
predefined_lists = {
    "My Watchlist": ["TICKER1", "TICKER2", ...],
    "S&P 500": [...],
    ...
}
```

### Adjust RP Threshold
The default RP threshold is 70. You can modify this in the `evaluate_minervini_criteria` function:

```python
'c1_rp_above_70': rp is not None and rp > 70,  # Change 70 to your preferred value
```

### Change Concurrent Workers
Modify the `max_workers` parameter in the scan function:

```python
scan_stocks(tickers, max_workers=10)  # Increase for faster scanning
```

## Resources

- [Mark Minervini's Website](https://www.minervini.com/)
- [Trade Like a Stock Market Wizard (Book)](https://www.amazon.com/Trade-Like-Stock-Market-Wizard/dp/0071807225)
- [Yahoo Finance](https://finance.yahoo.com/)

## License

This project is licensed under the Apache License 2.0 - see the [LICENSE](LICENSE) file for details.

## Contributing

Feel free to submit issues, fork the repository, and create pull requests for any improvements.

---

**Version**: 1.0.0  
**Last Updated**: January 2026
