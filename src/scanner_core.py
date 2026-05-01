import pandas as pd
import yfinance as yf
import numpy as np
from datetime import datetime, timedelta
import logging
import time
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# Setup logging
logger = logging.getLogger("ScannerCore")

# Rate limiting configuration
RATE_LIMIT_DELAY = 0.5  # 0.5 seconds between stocks to avoid rate limiting

# Color palette matching the indicator (kept for compatibility)
COLOR_PALETTE = [
    '#CC0000', '#FF1A1A', '#FF4D1A', '#FF751A', '#FF9933', 
    '#FFB84D', '#FFD966', '#99CCFF', '#66B2FF', '#3399FF', '#00F2FE'
]

def generate_stock_chart(ticker, period='6mo', include_volume=True):
    """
    Generate an interactive plotly chart for a stock with technical indicators
    
    Args:
        ticker: Stock ticker symbol
        period: Time period ('3mo', '6mo', '1y', '2y')
        include_volume: Whether to include volume subplot
    
    Returns:
        plotly figure object
    """
    try:
        # Fetch stock data
        stock = yf.Ticker(ticker)
        data = stock.history(period=period)
        
        if data.empty:
            return None
        
        # Calculate moving averages
        data['SMA_50'] = data['Close'].rolling(window=50).mean()
        data['SMA_150'] = data['Close'].rolling(window=150).mean()
        data['SMA_200'] = data['Close'].rolling(window=200).mean()
        
        # Create subplots
        if include_volume:
            fig = make_subplots(
                rows=2, cols=1,
                shared_xaxes=True,
                vertical_spacing=0.03,
                row_heights=[0.7, 0.3],
                subplot_titles=(f'{ticker} Price Chart', 'Volume')
            )
        else:
            fig = go.Figure()
        
        # Add candlestick chart
        candlestick = go.Candlestick(
            x=data.index,
            open=data['Open'],
            high=data['High'],
            low=data['Low'],
            close=data['Close'],
            name='Price',
            increasing_line_color='#26a69a',
            decreasing_line_color='#ef5350'
        )
        
        if include_volume:
            fig.add_trace(candlestick, row=1, col=1)
        else:
            fig.add_trace(candlestick)
        
        # Add moving averages
        ma_configs = [
            ('SMA_50', '#2196F3', '50 MA'),
            ('SMA_150', '#FF9800', '150 MA'),
            ('SMA_200', '#F44336', '200 MA')
        ]
        
        for ma_col, color, name in ma_configs:
            if ma_col in data.columns:
                ma_trace = go.Scatter(
                    x=data.index,
                    y=data[ma_col],
                    name=name,
                    line=dict(color=color, width=2),
                    opacity=0.7
                )
                if include_volume:
                    fig.add_trace(ma_trace, row=1, col=1)
                else:
                    fig.add_trace(ma_trace)
        
        # Add volume bars
        if include_volume:
            colors = ['#26a69a' if data['Close'].iloc[i] >= data['Open'].iloc[i] 
                     else '#ef5350' for i in range(len(data))]
            
            volume_trace = go.Bar(
                x=data.index,
                y=data['Volume'],
                name='Volume',
                marker_color=colors,
                opacity=0.5
            )
            fig.add_trace(volume_trace, row=2, col=1)
        
        # Update layout
        fig.update_layout(
            title=f'{ticker} - Technical Analysis',
            xaxis_title='Date',
            yaxis_title='Price ($)',
            template='plotly_dark',
            height=600 if include_volume else 500,
            showlegend=True,
            hovermode='x unified',
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            )
        )
        
        # Update axes
        fig.update_xaxes(rangeslider_visible=False)
        
        if include_volume:
            fig.update_yaxes(title_text="Price ($)", row=1, col=1)
            fig.update_yaxes(title_text="Volume", row=2, col=1)
        
        return fig
        
    except Exception as e:
        logger.error(f"Error generating chart for {ticker}: {str(e)}")
        return None

def calculate_sma(data, period):
    """Calculate Simple Moving Average"""
    return data['Close'].rolling(window=period).mean()

def calculate_52week_high_low(data):
    """Calculate 52-week high and low"""
    high_52w = data['High'].rolling(window=252, min_periods=1).max()
    low_52w = data['Low'].rolling(window=252, min_periods=1).min()
    return high_52w, low_52w

def calculate_atr(data, period=14):
    """Calculate Average True Range (ATR)"""
    high_low = data['High'] - data['Low']
    high_close = abs(data['High'] - data['Close'].shift())
    low_close = abs(data['Low'] - data['Close'].shift())
    
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    atr = true_range.rolling(window=period).mean()
    return atr

def detect_consolidation(data, lookback=40):
    """Detect if stock is currently consolidating"""
    if len(data) < lookback: return False
    recent_data = data.tail(lookback)
    high, low = recent_data['High'].max(), recent_data['Low'].min()
    current_price = data['Close'].iloc[-1]
    price_range = ((high - low) / low) * 100
    is_consolidating = price_range < 25
    return is_consolidating

def detect_volatility_contraction(data):
    """Detect progressive volatility contractions"""
    if len(data) < 60: return 0, False
    atr_10 = calculate_atr(data, 10).iloc[-1]
    atr_20 = calculate_atr(data, 20).iloc[-1]
    atr_30 = calculate_atr(data, 30).iloc[-1]
    
    contraction_count = 0
    if atr_10 < atr_20: contraction_count += 1
    if atr_20 < atr_30: contraction_count += 1
    
    is_contracting = contraction_count >= 2
    return contraction_count, is_contracting

def detect_volume_dryup(data):
    """Detect volume dry-up pattern"""
    if len(data) < 50: return False
    recent_volume = data['Volume'].tail(10).mean()
    avg_volume = data['Volume'].tail(50).mean()
    volume_ratio = recent_volume / avg_volume if avg_volume > 0 else 1
    is_drying_up = volume_ratio < 0.7
    return is_drying_up

def calculate_tightness_score(data, lookback=20):
    """Calculate how "tight" the consolidation is (0-100 scale)"""
    if len(data) < lookback: return 0
    recent_data = data.tail(lookback)
    high, low = recent_data['High'].max(), recent_data['Low'].min()
    price_range_pct = ((high - low) / low) * 100
    
    if price_range_pct <= 2: tightness = 100
    elif price_range_pct >= 10: tightness = 0
    else: tightness = 100 - ((price_range_pct - 2) / 8 * 100)
    return round(tightness, 1)

def calculate_distance_from_pivot(data, lookback=60):
    """Calculate distance from pivot point (recent high)"""
    if len(data) < lookback: return 0
    recent_data = data.tail(lookback)
    pivot_high = recent_data['High'].max()
    current_price = data['Close'].iloc[-1]
    distance = ((current_price / pivot_high) - 1) * 100
    return round(distance, 2)

def classify_vcp_stage(is_consolidating, is_contracting, distance_from_pivot, tightness_score, volume_drying_up):
    """Classify the VCP stage"""
    if distance_from_pivot > 0 and distance_from_pivot < 5: return 'Breakout'
    if is_consolidating and tightness_score >= 70 and abs(distance_from_pivot) < 5: return 'Ready'
    if is_consolidating and is_contracting and volume_drying_up: return 'Contracting'
    if distance_from_pivot < -10: return 'Extended'
    return '-'

def calculate_vcp_metrics(data):
    """Calculate all VCP-related metrics"""
    try:
        is_consolidating = detect_consolidation(data)
        contraction_count, is_contracting = detect_volatility_contraction(data)
        volume_drying_up = detect_volume_dryup(data)
        tightness_score = calculate_tightness_score(data)
        distance_from_pivot = calculate_distance_from_pivot(data)
        vcp_stage = classify_vcp_stage(is_consolidating, is_contracting, distance_from_pivot, tightness_score, volume_drying_up)
        
        return {
            'is_consolidating': is_consolidating,
            'volatility_contracting': is_contracting,
            'volume_drying_up': volume_drying_up,
            'distance_from_pivot': distance_from_pivot,
            'vcp_stage': vcp_stage,
            'contraction_count': contraction_count,
            'tightness_score': tightness_score,
        }
    except Exception as e:
        return {
            'is_consolidating': False, 'volatility_contracting': False, 'volume_drying_up': False,
            'distance_from_pivot': 0, 'vcp_stage': 'No Pattern', 'contraction_count': 0, 'tightness_score': 0,
        }

# Global cache for universe returns
_universe_cache = {'returns': None, 'timestamp': None}

def get_sp500_tickers():
    """Get a representative list of S&P 500 stocks for RS calculation"""
    return [
        'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'META', 'TSLA', 'BRK-B', 'UNH', 'JNJ', 'V', 'XOM', 'WMT', 'JPM', 
        'LLY', 'MA', 'PG', 'AVGO', 'HD', 'CVX', 'MRK', 'ABBV', 'COST', 'KO', 'PEP', 'ADBE', 'CRM', 'MCD', 'CSCO', 
        'TMO', 'ACN', 'ABT', 'NFLX', 'AMD', 'LIN', 'DHR', 'NKE', 'VZ', 'CMCSA', 'TXN', 'NEE', 'PM', 'INTC', 'UPS', 
        'RTX', 'ORCL', 'HON', 'QCOM', 'INTU', 'COP', 'AMGN', 'SPGI', 'LOW', 'BA', 'SBUX', 'UNP', 'GE', 'CAT', 'AMAT', 
        'ELV', 'DE', 'PLD', 'GS', 'BLK', 'MDT', 'ADP', 'BKNG', 'TJX', 'GILD', 'MMC', 'SYK', 'VRTX', 'ADI', 'REGN', 
        'CI', 'AMT', 'LRCX', 'C', 'MDLZ', 'ZTS', 'SCHW', 'PGR', 'MO', 'CB', 'ETN', 'SO', 'DUK', 'ISRG', 'BMY', 'BSX', 
        'NOC', 'BDX', 'SLB', 'ITW', 'EOG', 'APD', 'CME', 'MMM', 'PNC', 'AON'
    ]

def calculate_universe_returns(end_date):
    """Calculate 1-year returns for the entire reference universe"""
    global _universe_cache
    if _universe_cache['returns'] and _universe_cache['timestamp']:
        if (datetime.now() - _universe_cache['timestamp']).total_seconds() < 86400:
            return _universe_cache['returns']
    
    universe_tickers = get_sp500_tickers()
    start_date = end_date - timedelta(days=400)
    universe_returns = {}
    
    for ticker in universe_tickers:
        try:
            stock = yf.Ticker(ticker)
            data = stock.history(start=start_date, end=end_date)
            if len(data) >= 252:
                year_return = (data['Close'].iloc[-1] / data['Close'].iloc[-252] - 1) * 100
                universe_returns[ticker] = year_return
        except: continue
            
    _universe_cache['returns'] = universe_returns
    _universe_cache['timestamp'] = datetime.now()
    return universe_returns

def calculate_relative_performance(ticker_data, spy_data, ticker_symbol=None):
    """Calculate relative performance using proper percentile ranking"""
    if ticker_data is None or len(ticker_data) < 252: return None
    try:
        ticker_return = (ticker_data['Close'].iloc[-1] / ticker_data['Close'].iloc[-252] - 1) * 100
        end_date = datetime.now()
        universe_returns = calculate_universe_returns(end_date)
        if not universe_returns: return None
        
        if ticker_symbol and ticker_symbol not in universe_returns:
            universe_returns[ticker_symbol] = ticker_return
        
        all_returns = sorted(universe_returns.values())
        position = sum(1 for r in all_returns if r < ticker_return)
        percentile = (position / len(all_returns)) * 100
        return round(percentile, 1)
    except Exception:
        # Fallback
        if spy_data is not None and len(spy_data) >= 252:
            ticker_return = (ticker_data['Close'].iloc[-1] / ticker_data['Close'].iloc[-252] - 1) * 100
            spy_return = (spy_data['Close'].iloc[-1] / spy_data['Close'].iloc[-252] - 1) * 100
            relative_return = ticker_return - spy_return
            percentile = 50 + (relative_return / 20) * 30
            return max(0, min(100, percentile))
        return None

# ============================================================================
# ADVANCED MINERVINI CRITERIA - Volume, Stage, Base, Fundamentals, Risk
# ============================================================================

def analyze_breakout_volume(data):
    """Check if current volume is 40%+ above 50-day average"""
    if len(data) < 50:
        return False, 0
    
    current_volume = data['Volume'].iloc[-1]
    avg_volume_50 = data['Volume'].tail(50).mean()
    volume_ratio = (current_volume / avg_volume_50) if avg_volume_50 > 0 else 0
    
    is_breakout_volume = volume_ratio >= 1.4  # 40% above average
    return is_breakout_volume, round(volume_ratio, 2)

def detect_pocket_pivot(data):
    """Detect pocket pivot - volume > highest down-day volume in last 10 days"""
    if len(data) < 10:
        return False
    
    recent_data = data.tail(10)
    current_volume = data['Volume'].iloc[-1]
    
    # Find down days (close < open)
    down_days = recent_data[recent_data['Close'] < recent_data['Open']]
    
    if len(down_days) == 0:
        return False
    
    max_down_volume = down_days['Volume'].max()
    return current_volume > max_down_volume

def check_sma200_trending_up_1month(sma_200):
    """Verify 200MA is consistently trending up for 1 month minimum"""
    if len(sma_200) < 30:
        return False
    
    # Check last 20 trading days (approx 1 month)
    recent_sma = sma_200.tail(20)
    
    # Count how many days the SMA increased
    increases = (recent_sma.diff() > 0).sum()
    
    # Require at least 70% of days showing uptrend (14 out of 20)
    return increases >= 14

def check_price_above_200ema_1to2months(data, sma_200):
    """Check if price has been above 200 EMA for 1-2 months"""
    if len(data) < 40 or len(sma_200) < 40:
        return False
    
    # Check last 20-40 trading days (approx 1-2 months)
    recent_data = data.tail(40)
    recent_sma_200 = sma_200.tail(40)
    
    # Count how many days price was above 200 EMA
    days_above = (recent_data['Close'] > recent_sma_200).sum()
    
    # Require at least 80% of days above 200 EMA (32 out of 40 days)
    return days_above >= 32

def calculate_distance_from_low_score(current_price, low_52w):
    """Calculate preference score based on distance from 52-week low"""
    pct_above_low = ((current_price / low_52w) - 1) * 100
    
    if pct_above_low < 30:
        return 0  # Fail
    elif pct_above_low < 50:
        return 1  # Meets minimum
    elif pct_above_low < 100:
        return 2  # Preferred
    else:
        return 3  # Highly preferred

def detect_market_stage(data):
    """Detect Weinstein Stage (1=Basing, 2=Advancing, 3=Topping, 4=Declining)"""
    if len(data) < 200:
        return 0, "Unknown"
    
    sma_150 = calculate_sma(data, 150)
    sma_200 = calculate_sma(data, 200)
    current_price = data['Close'].iloc[-1]
    current_sma_150 = sma_150.iloc[-1]
    current_sma_200 = sma_200.iloc[-1]
    
    # Check if 200MA is trending
    sma_200_slope = (sma_200.iloc[-1] - sma_200.iloc[-20]) / sma_200.iloc[-20] if len(sma_200) >= 20 else 0
    
    # Stage 2: Advancing (ideal for buying)
    if (current_price > current_sma_150 > current_sma_200 and sma_200_slope > 0):
        return 2, "Stage 2 (Advancing)"
    
    # Stage 1: Basing
    elif abs(sma_200_slope) < 0.01 and current_price > current_sma_200 * 0.95:
        return 1, "Stage 1 (Basing)"
    
    # Stage 4: Declining
    elif current_price < current_sma_200 and sma_200_slope < 0:
        return 4, "Stage 4 (Declining)"
    
    # Stage 3: Topping
    else:
        return 3, "Stage 3 (Topping)"

def detect_base_pattern(data, min_weeks=7):
    """Detect if stock is forming a proper base (7-8 weeks minimum)"""
    min_days = min_weeks * 5  # Trading days
    
    if len(data) < min_days:
        return False, None, 0
    
    recent_data = data.tail(min_days)
    high = recent_data['High'].max()
    low = recent_data['Low'].min()
    price_range_pct = ((high - low) / low) * 100
    
    # Base should be relatively tight (< 35% range)
    if price_range_pct > 35:
        return False, None, 0
    
    # Detect pattern type based on shape
    mid_point = len(recent_data) // 2
    first_half_avg = recent_data['Close'].iloc[:mid_point].mean()
    second_half_avg = recent_data['Close'].iloc[mid_point:].mean()
    
    if second_half_avg > first_half_avg * 1.02:
        pattern = "Ascending Base"
    elif abs(second_half_avg - first_half_avg) / first_half_avg < 0.02:
        pattern = "Flat Base"
    else:
        pattern = "Cup Pattern"
    
    weeks_in_base = len(recent_data) / 5
    return True, pattern, round(weeks_in_base, 1)

def get_comprehensive_fundamentals(ticker_obj):
    """Fetch comprehensive fundamental data"""
    try:
        info = ticker_obj.info
        
        # EPS Growth
        eps_growth_quarterly = info.get('earningsQuarterlyGrowth', None)
        if eps_growth_quarterly:
            eps_growth_quarterly *= 100
        
        # Revenue Growth
        revenue_growth = info.get('revenueGrowth', None)
        if revenue_growth:
            revenue_growth *= 100
        
        # ROE
        roe = info.get('returnOnEquity', None)
        if roe:
            roe *= 100
        
        # Institutional Ownership
        institutional_pct = info.get('heldPercentInstitutions', None)
        if institutional_pct:
            institutional_pct *= 100
        
        # Check if fundamentals are strong
        strong_fundamentals = (
            (eps_growth_quarterly and eps_growth_quarterly >= 25) and
            (revenue_growth and revenue_growth >= 25) and
            (roe and roe >= 17)
        )
        
        return {
            'eps_growth': round(eps_growth_quarterly, 1) if eps_growth_quarterly else None,
            'revenue_growth': round(revenue_growth, 1) if revenue_growth else None,
            'roe': round(roe, 1) if roe else None,
            'institutional_ownership': round(institutional_pct, 1) if institutional_pct else None,
            'has_strong_fundamentals': strong_fundamentals
        }
    except Exception as e:
        return {
            'eps_growth': None,
            'revenue_growth': None,
            'roe': None,
            'institutional_ownership': None,
            'has_strong_fundamentals': False
        }

def identify_pivot_point(data, lookback=60):
    """Identify potential pivot point for entry"""
    if len(data) < lookback:
        return None, 0
    
    recent_data = data.tail(lookback)
    pivot_high = recent_data['High'].max()
    current_price = data['Close'].iloc[-1]
    
    # Distance from pivot
    distance_pct = ((current_price / pivot_high) - 1) * 100
    
    return pivot_high, distance_pct

def calculate_entry_quality_score(vcp_stage, stage, has_base, breakout_volume, fundamentals_strong):
    """Calculate overall entry quality score (0-100)"""
    score = 0
    
    # VCP Stage (30 points)
    vcp_scores = {'Breakout': 30, 'Ready': 25, 'Contracting': 15, 'Extended': 0, '-': 0}
    score += vcp_scores.get(vcp_stage, 0)
    
    # Market Stage (20 points)
    if stage == 2:
        score += 20
    elif stage == 1:
        score += 10
    
    # Base Formation (20 points)
    if has_base:
        score += 20
    
    # Volume (15 points)
    if breakout_volume:
        score += 15
    
    # Fundamentals (15 points)
    if fundamentals_strong:
        score += 15
    
    return score

def calculate_stop_loss(current_price, atr, max_loss_pct=7.5):
    """Calculate optimal stop loss level"""
    # ATR-based stop (2x ATR below entry)
    atr_stop = current_price - (2 * atr)
    
    # Percentage-based stop (7-8% max)
    pct_stop = current_price * (1 - max_loss_pct / 100)
    
    # Use the tighter of the two
    stop_loss = max(atr_stop, pct_stop)
    stop_distance_pct = ((current_price - stop_loss) / current_price) * 100
    
    return round(stop_loss, 2), round(stop_distance_pct, 2)

def calculate_position_size(account_size, risk_per_trade_pct, entry_price, stop_loss):
    """Calculate position size based on risk"""
    risk_amount = account_size * (risk_per_trade_pct / 100)
    risk_per_share = entry_price - stop_loss
    
    if risk_per_share <= 0:
        return 0
    
    shares = int(risk_amount / risk_per_share)
    return shares

def calculate_risk_reward(entry_price, stop_loss, target_price):
    """Calculate risk/reward ratio"""
    risk = entry_price - stop_loss
    reward = target_price - entry_price
    
    if risk <= 0:
        return 0
    
    return round(reward / risk, 2)

# ============================================================================
# CRITICAL MISSING COMPONENTS - Industry Groups, Market Timing, Fundamentals
# ============================================================================

def get_industry_sector(ticker_obj):
    """Get industry and sector classification"""
    try:
        info = ticker_obj.info
        return {
            'sector': info.get('sector', 'Unknown'),
            'industry': info.get('industry', 'Unknown')
        }
    except:
        return {
            'sector': 'Unknown',
            'industry': 'Unknown'
        }

def calculate_group_relative_strength(ticker_data, sector_etf_symbol, ticker_symbol=None):
    """Calculate stock's RS vs its sector/industry group"""
    try:
        # Map sectors to their ETF equivalents
        sector_etf_map = {
            'Technology': 'XLK',
            'Healthcare': 'XLV',
            'Financial Services': 'XLF',
            'Financials': 'XLF',
            'Consumer Cyclical': 'XLY',
            'Consumer Defensive': 'XLP',
            'Industrials': 'XLI',
            'Energy': 'XLE',
            'Utilities': 'XLU',
            'Real Estate': 'XLRE',
            'Materials': 'XLB',
            'Communication Services': 'XLC',
            'Consumer Discretionary': 'XLY'
        }
        
        # Get the appropriate sector ETF
        etf_symbol = sector_etf_map.get(sector_etf_symbol, 'SPY')
        
        sector_etf = yf.Ticker(etf_symbol)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=400)
        sector_data = sector_etf.history(start=start_date, end=end_date)
        
        if sector_data.empty or len(sector_data) < 252:
            return None
        
        # Calculate 1-year returns
        ticker_return = (ticker_data['Close'].iloc[-1] / ticker_data['Close'].iloc[-252] - 1) * 100
        sector_return = (sector_data['Close'].iloc[-1] / sector_data['Close'].iloc[-252] - 1) * 100
        
        # RS vs sector
        relative_return = ticker_return - sector_return
        
        # Convert to percentile (0-100)
        # If stock outperforms sector by 20%+, it's in top tier
        percentile = 50 + (relative_return / 20) * 30
        group_rs = max(0, min(100, percentile))
        
        return round(group_rs, 1)
    except Exception as e:
        logger.warning(f"Error calculating group RS for {ticker_symbol}: {str(e)}")
        return None

def detect_market_regime():
    """Detect overall market condition (Bull/Bear/Correction)"""
    try:
        # Analyze major indices
        spy = yf.Ticker('SPY')
        qqq = yf.Ticker('QQQ')
        iwm = yf.Ticker('IWM')
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=300)
        
        spy_data = spy.history(start=start_date, end=end_date)
        qqq_data = qqq.history(start=start_date, end=end_date)
        iwm_data = iwm.history(start=start_date, end=end_date)
        
        if spy_data.empty:
            return "Unknown", 0
        
        # Calculate key metrics for SPY
        current_price = spy_data['Close'].iloc[-1]
        sma_50 = spy_data['Close'].rolling(50).mean().iloc[-1]
        sma_200 = spy_data['Close'].rolling(200).mean().iloc[-1]
        
        # Calculate slope of 200MA
        sma_200_series = spy_data['Close'].rolling(200).mean()
        sma_200_slope = (sma_200_series.iloc[-1] - sma_200_series.iloc[-20]) / sma_200_series.iloc[-20] if len(sma_200_series) >= 20 else 0
        
        # Count distribution days (down days on higher volume in last 25 days)
        recent_data = spy_data.tail(25)
        avg_volume = recent_data['Volume'].mean()
        distribution_days = 0
        for i in range(len(recent_data)):
            if recent_data['Close'].iloc[i] < recent_data['Close'].iloc[i-1] if i > 0 else False:
                if recent_data['Volume'].iloc[i] > avg_volume:
                    distribution_days += 1
        
        # Determine regime
        regime_score = 0
        
        # Price vs MAs (40 points)
        if current_price > sma_50 > sma_200:
            regime_score += 40
        elif current_price > sma_50:
            regime_score += 20
        elif current_price > sma_200:
            regime_score += 10
        
        # 200MA slope (30 points)
        if sma_200_slope > 0.02:  # Strong uptrend
            regime_score += 30
        elif sma_200_slope > 0:
            regime_score += 15
        
        # Distribution days (30 points) - fewer is better
        if distribution_days <= 2:
            regime_score += 30
        elif distribution_days <= 4:
            regime_score += 15
        elif distribution_days <= 6:
            regime_score += 5
        
        # Classify regime
        if regime_score >= 70:
            regime = "Bull Confirmed"
        elif regime_score >= 50:
            regime = "Bull Tentative"
        elif regime_score >= 30:
            regime = "Correction"
        else:
            regime = "Bear Market"
        
        return regime, regime_score
        
    except Exception as e:
        logger.warning(f"Error detecting market regime: {str(e)}")
        return "Unknown", 0

def check_eps_acceleration(ticker_obj):
    """Check if EPS growth is accelerating (growth rate increasing)"""
    try:
        # Get quarterly earnings data
        quarterly_earnings = ticker_obj.quarterly_earnings
        
        if quarterly_earnings is None or len(quarterly_earnings) < 4:
            return False, None, []
        
        # Calculate YoY growth for last 3 quarters
        growth_rates = []
        for i in range(min(3, len(quarterly_earnings) - 4)):
            current_eps = quarterly_earnings.iloc[i]['Earnings']
            year_ago_eps = quarterly_earnings.iloc[i + 4]['Earnings'] if i + 4 < len(quarterly_earnings) else None
            
            if year_ago_eps and year_ago_eps != 0:
                growth_rate = ((current_eps / year_ago_eps) - 1) * 100
                growth_rates.append(growth_rate)
        
        if len(growth_rates) < 2:
            return False, None, growth_rates
        
        # Check if growth is accelerating (most recent > previous)
        is_accelerating = growth_rates[0] > growth_rates[1]
        
        # Average growth rate
        avg_growth = sum(growth_rates) / len(growth_rates) if growth_rates else None
        
        return is_accelerating, avg_growth, growth_rates
        
    except Exception as e:
        logger.warning(f"Error checking EPS acceleration: {str(e)}")
        return False, None, []

def calculate_obv(data):
    """Calculate On-Balance Volume (OBV) - accumulation/distribution indicator"""
    try:
        if len(data) < 2:
            return pd.Series([0] * len(data), index=data.index)
        
        # Calculate price direction
        price_change = data['Close'].diff()
        
        # OBV calculation
        obv = pd.Series(index=data.index, dtype=float)
        obv.iloc[0] = data['Volume'].iloc[0]
        
        for i in range(1, len(data)):
            if price_change.iloc[i] > 0:
                obv.iloc[i] = obv.iloc[i-1] + data['Volume'].iloc[i]
            elif price_change.iloc[i] < 0:
                obv.iloc[i] = obv.iloc[i-1] - data['Volume'].iloc[i]
            else:
                obv.iloc[i] = obv.iloc[i-1]
        
        return obv
    except Exception as e:
        logger.warning(f"Error calculating OBV: {str(e)}")
        return pd.Series([0] * len(data), index=data.index)

def analyze_obv_trend(data):
    """Analyze OBV trend to detect accumulation or distribution"""
    try:
        obv = calculate_obv(data)
        
        if len(obv) < 50:
            return "Unknown", 0
        
        # Calculate OBV moving averages
        obv_sma_20 = obv.rolling(20).mean()
        obv_sma_50 = obv.rolling(50).mean()
        
        current_obv = obv.iloc[-1]
        obv_20 = obv_sma_20.iloc[-1]
        obv_50 = obv_sma_50.iloc[-1]
        
        # Calculate OBV slope (last 20 days)
        obv_recent = obv.tail(20)
        obv_slope = (obv_recent.iloc[-1] - obv_recent.iloc[0]) / obv_recent.iloc[0] if obv_recent.iloc[0] != 0 else 0
        
        # Determine trend
        if current_obv > obv_20 > obv_50 and obv_slope > 0:
            trend = "Strong Accumulation"
            score = 3
        elif current_obv > obv_20 and obv_slope > 0:
            trend = "Accumulation"
            score = 2
        elif current_obv < obv_20 < obv_50 and obv_slope < 0:
            trend = "Distribution"
            score = -1
        else:
            trend = "Neutral"
            score = 0
        
        return trend, score
        
    except Exception as e:
        logger.warning(f"Error analyzing OBV trend: {str(e)}")
        return "Unknown", 0

def calculate_price_target(entry_price, base_high, base_low):
    """Calculate price target based on base depth (Minervini method)"""
    try:
        base_depth = base_high - base_low
        
        # Conservative target: 1.5x base depth
        conservative_target = entry_price + (base_depth * 1.5)
        
        # Aggressive target: 2.0x base depth
        aggressive_target = entry_price + (base_depth * 2.0)
        
        return {
            'conservative': round(conservative_target, 2),
            'aggressive': round(aggressive_target, 2),
            'base_depth': round(base_depth, 2)
        }
    except:
        return {
            'conservative': None,
            'aggressive': None,
            'base_depth': None
        }

# ============================================================================
# MAIN EVALUATION FUNCTION (Enhanced)
# ============================================================================

def evaluate_minervini_criteria(ticker, period='1y'):
    """
    Evaluate a stock against comprehensive Minervini criteria
    Returns dict with all evaluation metrics
    """
    # Rate limiting to avoid Yahoo Finance API blocks
    time.sleep(RATE_LIMIT_DELAY)
    
    try:
        stock = yf.Ticker(ticker)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=400)
        
        data = stock.history(start=start_date, end=end_date)
        if data.empty or len(data) < 200: return None
        
        spy = yf.Ticker('SPY')
        spy_data = spy.history(start=start_date, end=end_date)
        
        # Calculate technical indicators
        sma_50 = calculate_sma(data, 50)
        sma_150 = calculate_sma(data, 150)
        sma_200 = calculate_sma(data, 200)
        high_52w, low_52w = calculate_52week_high_low(data)
        atr = calculate_atr(data, 14)
        
        current_price = data['Close'].iloc[-1]
        current_sma_50 = sma_50.iloc[-1]
        current_sma_150 = sma_150.iloc[-1]
        current_sma_200 = sma_200.iloc[-1]
        current_high_52w = high_52w.iloc[-1]
        current_low_52w = low_52w.iloc[-1]
        current_atr = atr.iloc[-1]
        sma_200_30_ago = sma_200.iloc[-30] if len(sma_200) >= 30 else sma_200.iloc[0]
        
        # Calculate existing metrics
        rp = calculate_relative_performance(data, spy_data, ticker_symbol=ticker)
        vcp_metrics = calculate_vcp_metrics(data)
        
        # ===== NEW COMPREHENSIVE ANALYSIS =====
        
        # Volume Analysis
        breakout_volume, volume_ratio = analyze_breakout_volume(data)
        pocket_pivot = detect_pocket_pivot(data)
        
        # Enhanced 200MA Trending Check
        sma200_trending_1month = check_sma200_trending_up_1month(sma_200)
        
        # Distance from Low Score
        low_distance_score = calculate_distance_from_low_score(current_price, current_low_52w)
        
        # Stage Analysis
        stage_num, stage_name = detect_market_stage(data)
        
        # Base Pattern Detection
        has_base, base_pattern, base_weeks = detect_base_pattern(data, min_weeks=7)
        
        # Comprehensive Fundamentals
        fundamentals = get_comprehensive_fundamentals(stock)
        
        # ===== CRITICAL MISSING COMPONENTS =====
        
        # Industry/Sector Classification
        industry_sector = get_industry_sector(stock)
        sector = industry_sector['sector']
        industry = industry_sector['industry']
        
        # Group Relative Strength (vs sector)
        group_rs = calculate_group_relative_strength(data, sector, ticker_symbol=ticker)
        
        # Market Regime Detection (cached for performance - call once per scan session)
        # For now, call it each time (can be optimized later with caching)
        market_regime, market_score = detect_market_regime()
        
        # EPS Acceleration Check
        eps_accelerating, eps_avg_growth, eps_growth_rates = check_eps_acceleration(stock)
        
        # OBV Analysis (Accumulation/Distribution)
        obv_trend, obv_score = analyze_obv_trend(data)
        
        # Price Target Calculation (based on base if exists)
        if has_base and base_pattern:
            # Get base high/low from recent data
            base_data = data.tail(int(base_weeks * 5)) if base_weeks > 0 else data.tail(35)
            base_high = base_data['High'].max()
            base_low = base_data['Low'].min()
            price_targets = calculate_price_target(current_price, base_high, base_low)
        else:
            price_targets = {'conservative': None, 'aggressive': None, 'base_depth': None}
        
        # Pivot Point Analysis
        pivot_high, pivot_distance = identify_pivot_point(data, lookback=60)
        
        # Entry Quality Score
        entry_quality = calculate_entry_quality_score(
            vcp_metrics['vcp_stage'],
            stage_num,
            has_base,
            breakout_volume,
            fundamentals['has_strong_fundamentals']
        )
        
        # Risk Management
        stop_loss, stop_distance_pct = calculate_stop_loss(current_price, current_atr, max_loss_pct=7.5)
        
        # ===== ORIGINAL CRITERIA (PRESERVED) =====
        c1 = rp is not None and rp > 70
        c2 = current_price > current_sma_50
        c3 = current_price > current_sma_150
        c4 = current_price > current_sma_200
        c5 = current_sma_50 > current_sma_150
        c6 = current_sma_50 > current_sma_200
        c7 = current_sma_150 > current_sma_200
        c8 = current_price >= current_low_52w * 1.30
        c9 = current_price >= current_high_52w * 0.75
        
        # Enhanced C10: 200 EMA trending up for at least 1 month
        c10 = sma200_trending_1month
        
        # New C11: Price above 200 EMA for 1-2 months
        price_above_200ema_1to2months = check_price_above_200ema_1to2months(data, sma_200)
        c11 = price_above_200ema_1to2months
        
        score = sum([c1, c2, c3, c4, c5, c6, c7, c8, c9, c10, c11])
        
        # Return comprehensive results (preserving all original fields + new ones)
        return {
            # Original fields (preserved for backward compatibility)
            'ticker': ticker,
            'score': score,
            'price': current_price,
            'color': COLOR_PALETTE[score] if score < len(COLOR_PALETTE) else COLOR_PALETTE[-1],
            'c1_rp_above_70': c1, 
            'c2_price_above_sma50': c2, 
            'c3_price_above_sma150': c3,
            'c4_price_above_sma200': c4, 
            'c5_sma50_above_sma150': c5, 
            'c6_sma50_above_sma200': c6,
            'c7_sma150_above_sma200': c7, 
            'c8_price_30pct_above_low': c8, 
            'c9_price_within_25pct_high': c9,
            'c10_sma200_trending_1month': c10,
            'c11_price_above_200ema_1to2months': c11,
            'rp': rp, 
            'sma_50': current_sma_50, 
            'sma_150': current_sma_150, 
            'sma_200': current_sma_200,
            'high_52w': current_high_52w, 
            'low_52w': current_low_52w,
            'pct_from_high': ((current_price / current_high_52w - 1) * 100),
            'pct_from_low': ((current_price / current_low_52w - 1) * 100),
            'vcp_stage': vcp_metrics['vcp_stage'],
            'tightness_score': vcp_metrics['tightness_score'],
            'distance_from_pivot': vcp_metrics['distance_from_pivot'],
            'is_consolidating': vcp_metrics['is_consolidating'],
            'volatility_contracting': vcp_metrics['volatility_contracting'],
            'volume_drying_up': vcp_metrics['volume_drying_up'],
            'contraction_count': vcp_metrics['contraction_count'],
            
            # ===== NEW COMPREHENSIVE FIELDS =====
            # Volume Analysis
            'breakout_volume': breakout_volume,
            'volume_ratio': volume_ratio,
            'pocket_pivot': pocket_pivot,
            
            # Enhanced Criteria
            'price_above_200ema_1to2months': price_above_200ema_1to2months,
            'low_distance_score': low_distance_score,
            
            # Stage Analysis
            'stage': stage_num,
            'stage_name': stage_name,
            
            # Base Pattern
            'has_base': has_base,
            'base_pattern': base_pattern if base_pattern else '-',
            'base_weeks': base_weeks,
            
            # Fundamentals
            'eps_growth': fundamentals['eps_growth'],
            'revenue_growth': fundamentals['revenue_growth'],
            'roe': fundamentals['roe'],
            'institutional_ownership': fundamentals['institutional_ownership'],
            'has_strong_fundamentals': fundamentals['has_strong_fundamentals'],
            
            # Entry Timing
            'pivot_high': pivot_high,
            'pivot_distance': pivot_distance,
            'entry_quality_score': entry_quality,
            
            # Risk Management
            'atr': round(current_atr, 2),
            'stop_loss': stop_loss,
            'stop_distance_pct': stop_distance_pct,
            
            # ===== CRITICAL MISSING COMPONENTS =====
            # Industry/Sector
            'sector': sector,
            'industry': industry,
            'group_rs': group_rs,
            
            # Market Timing
            'market_regime': market_regime,
            'market_score': market_score,
            
            # EPS Acceleration
            'eps_accelerating': eps_accelerating,
            'eps_avg_growth': eps_avg_growth,
            'eps_growth_rates': eps_growth_rates,
            
            # Accumulation/Distribution
            'obv_trend': obv_trend,
            'obv_score': obv_score,
            
            # Price Targets
            'target_conservative': price_targets['conservative'],
            'target_aggressive': price_targets['aggressive'],
            'base_depth': price_targets['base_depth'],
        }
    except Exception as e:
        logger.warning(f"Error processing {ticker}: {str(e)}")
        return None
