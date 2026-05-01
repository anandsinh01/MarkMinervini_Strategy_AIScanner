import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

"""
Test script for Minervini Trend Template Scanner
Validates the core logic without Streamlit
"""

import pandas as pd
import yfinance as yf
import numpy as np
from datetime import datetime, timedelta

def calculate_sma(data, period):
    """Calculate Simple Moving Average"""
    return data['Close'].rolling(window=period).mean()

def calculate_52week_high_low(data):
    """Calculate 52-week high and low"""
    high_52w = data['High'].rolling(window=252, min_periods=1).max()
    low_52w = data['Low'].rolling(window=252, min_periods=1).min()
    return high_52w, low_52w

def calculate_relative_performance(ticker_data, spy_data):
    """Calculate relative performance vs SPY"""
    if ticker_data is None or spy_data is None or len(ticker_data) < 252 or len(spy_data) < 252:
        return None
    
    ticker_return = (ticker_data['Close'].iloc[-1] / ticker_data['Close'].iloc[-252] - 1) * 100
    spy_return = (spy_data['Close'].iloc[-1] / spy_data['Close'].iloc[-252] - 1) * 100
    
    relative_return = ticker_return - spy_return
    percentile = 50 + (relative_return / 20) * 30
    percentile = max(0, min(100, percentile))
    
    return percentile

def evaluate_minervini_criteria(ticker):
    """Evaluate all 10 Minervini Trend Template criteria"""
    print(f"\nEvaluating {ticker}...")
    
    try:
        # Download stock data
        stock = yf.Ticker(ticker)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=400)
        
        data = stock.history(start=start_date, end=end_date)
        
        if data.empty or len(data) < 200:
            print(f"  ❌ Insufficient data for {ticker}")
            return None
        
        # Get SPY data
        spy = yf.Ticker('SPY')
        spy_data = spy.history(start=start_date, end=end_date)
        
        # Calculate indicators
        sma_50 = calculate_sma(data, 50)
        sma_150 = calculate_sma(data, 150)
        sma_200 = calculate_sma(data, 200)
        high_52w, low_52w = calculate_52week_high_low(data)
        
        # Get current values
        current_price = data['Close'].iloc[-1]
        current_sma_50 = sma_50.iloc[-1]
        current_sma_150 = sma_150.iloc[-1]
        current_sma_200 = sma_200.iloc[-1]
        current_high_52w = high_52w.iloc[-1]
        current_low_52w = low_52w.iloc[-1]
        
        sma_200_30_ago = sma_200.iloc[-30] if len(sma_200) >= 30 else sma_200.iloc[0]
        
        # Calculate RP
        rp = calculate_relative_performance(data, spy_data)
        
        # Evaluate criteria
        criteria = {
            'c1_rp_above_70': rp is not None and rp > 70,
            'c2_price_above_sma50': current_price > current_sma_50,
            'c3_price_above_sma150': current_price > current_sma_150,
            'c4_price_above_sma200': current_price > current_sma_200,
            'c5_sma50_above_sma150': current_sma_50 > current_sma_150,
            'c6_sma50_above_sma200': current_sma_50 > current_sma_200,
            'c7_sma150_above_sma200': current_sma_150 > current_sma_200,
            'c8_price_30pct_above_low': current_price >= current_low_52w * 1.30,
            'c9_price_within_25pct_high': current_price >= current_high_52w * 0.75,
            'c10_sma200_rising': current_sma_200 > sma_200_30_ago,
        }
        
        score = sum(criteria.values())
        
        # Display results
        print(f"  ✓ {ticker} Analysis Complete")
        print(f"  Score: {score}/10")
        print(f"  Price: ${current_price:.2f}")
        print(f"  RP: {rp:.1f if rp else 'N/A'}")
        print(f"  % from 52W High: {((current_price / current_high_52w - 1) * 100):+.1f}%")
        print(f"  % from 52W Low: {((current_price / current_low_52w - 1) * 100):+.1f}%")
        print(f"\n  Criteria Breakdown:")
        print(f"    {'✓' if criteria['c1_rp_above_70'] else '✗'} RP > 70")
        print(f"    {'✓' if criteria['c2_price_above_sma50'] else '✗'} Price > SMA 50")
        print(f"    {'✓' if criteria['c3_price_above_sma150'] else '✗'} Price > SMA 150")
        print(f"    {'✓' if criteria['c4_price_above_sma200'] else '✗'} Price > SMA 200")
        print(f"    {'✓' if criteria['c5_sma50_above_sma150'] else '✗'} SMA 50 > SMA 150")
        print(f"    {'✓' if criteria['c6_sma50_above_sma200'] else '✗'} SMA 50 > SMA 200")
        print(f"    {'✓' if criteria['c7_sma150_above_sma200'] else '✗'} SMA 150 > SMA 200")
        print(f"    {'✓' if criteria['c8_price_30pct_above_low'] else '✗'} Price 30% > 52W Low")
        print(f"    {'✓' if criteria['c9_price_within_25pct_high'] else '✗'} Price w/in 25% of 52W High")
        print(f"    {'✓' if criteria['c10_sma200_rising'] else '✗'} SMA 200 Rising")
        
        return {
            'ticker': ticker,
            'score': score,
            'price': current_price,
            'rp': rp,
            **criteria
        }
        
    except Exception as e:
        print(f"  ❌ Error: {str(e)}")
        return None

if __name__ == "__main__":
    print("=" * 60)
    print("Minervini Trend Template Scanner - Test Script")
    print("=" * 60)
    
    # Test with a few popular stocks
    test_tickers = ['AAPL', 'MSFT', 'NVDA']
    
    results = []
    for ticker in test_tickers:
        result = evaluate_minervini_criteria(ticker)
        if result:
            results.append(result)
    
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    
    if results:
        df = pd.DataFrame(results)
        df = df.sort_values('score', ascending=False)
        
        print(f"\nScanned {len(results)} stocks:")
        for _, row in df.iterrows():
            print(f"  {row['ticker']}: {row['score']}/10 - ${row['price']:.2f}")
        
        print(f"\nAverage Score: {df['score'].mean():.1f}/10")
        print(f"Perfect Scores (10/10): {len(df[df['score'] == 10])}")
        print(f"High Scores (≥8): {len(df[df['score'] >= 8])}")
    else:
        print("No results obtained")
    
    print("\n✓ Test complete!")
