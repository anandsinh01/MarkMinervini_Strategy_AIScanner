"""
Enhanced Minervini Scanner with Automation Dashboard
Combines manual scanning with automated background scanning controls
"""

import streamlit as st
import pandas as pd
import sqlite3
import yaml
import subprocess
import psutil
import os
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from scanner_core import evaluate_minervini_criteria, COLOR_PALETTE, generate_stock_chart

# Page configuration
st.set_page_config(
    page_title="Minervini Scanner - Automated Dashboard",
    page_icon="📈",
    layout="wide"
)

# Initialize session state for filters to prevent persistence issues
if 'filter_reset_counter' not in st.session_state:
    st.session_state.filter_reset_counter = 0

# Force reset all filter keys if reset was requested
if st.session_state.get('force_reset_filters', False):
    filter_keys = [
        "min_entry_quality", "stage_filter", "require_eps", "require_revenue", 
        "require_roe", "require_all_fundamentals", "require_eps_accel",
        "min_group_rs", "sector_filter", "market_regime_filter", "obv_filter",
        "vcp_filter", "require_base", "min_base_weeks", 
        "require_breakout_vol", "require_pocket_pivot"
    ]
    for key in filter_keys:
        if key in st.session_state:
            del st.session_state[key]
    st.session_state.force_reset_filters = False
    st.session_state.filter_reset_counter += 1

# Custom CSS
st.markdown("""
<style>
    .status-running { color: #00FF00; font-weight: bold; }
    .status-stopped { color: #FF0000; font-weight: bold; }
    .alert-card { 
        padding: 10px; 
        border-radius: 5px; 
        background-color: #f0f2f6; 
        margin: 5px 0;
    }
</style>
""", unsafe_allow_html=True)

def load_config():
    """Load configuration from YAML"""
    try:
        with open('config.yaml', 'r') as f:
            return yaml.safe_load(f)
    except:
        return {}

def save_config(config):
    """Save configuration to YAML"""
    with open('config.yaml', 'w') as f:
        yaml.dump(config, f)

def is_scanner_running():
    """Check if automated scanner is running"""
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmdline = proc.info.get('cmdline', [])
            if cmdline and 'run_automated_scanner.py' in ' '.join(cmdline):
                return True, proc.info['pid']
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return False, None

def get_scan_history():
    """Get recent scan history from database"""
    try:
        conn = sqlite3.connect('data/scan_history.db')
        df = pd.read_sql_query('''
            SELECT timestamp, stocks_scanned, matches_found 
            FROM scan_history 
            ORDER BY id DESC 
            LIMIT 10
        ''', conn)
        conn.close()
        return df
    except:
        return pd.DataFrame()

def get_alert_history():
    """Get recent alerts from database"""
    try:
        conn = sqlite3.connect('data/scan_history.db')
        df = pd.read_sql_query('''
            SELECT ticker, score, vcp_stage, timestamp 
            FROM alert_history 
            ORDER BY id DESC 
            LIMIT 20
        ''', conn)
        conn.close()
        return df
    except:
        return pd.DataFrame()

def scan_stocks(tickers, max_workers=5):
    """Scan multiple stocks concurrently"""
    results = []
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_ticker = {executor.submit(evaluate_minervini_criteria, ticker): ticker for ticker in tickers}
        
        completed = 0
        total = len(tickers)
        
        for future in as_completed(future_to_ticker):
            ticker = future_to_ticker[future]
            try:
                result = future.result()
                if result:
                    results.append(result)
                completed += 1
                progress = completed / total
                progress_bar.progress(progress)
                status_text.text(f"Scanning {ticker}... ({completed}/{total})")
            except Exception as e:
                st.error(f"Error with {ticker}: {e}")
    
    progress_bar.empty()
    status_text.empty()
    
    return results

def display_results(results):
    """Display scan results in a formatted table with comprehensive Minervini criteria"""
    if not results:
        st.warning("No results to display")
        return
    
    df = pd.DataFrame(results)
    df = df.sort_values('entry_quality_score', ascending=False)  # Sort by entry quality
    
    # Create comprehensive display DataFrame
    display_df = pd.DataFrame({
        'Ticker': df['ticker'],
        'Score': df['score'],
        'Entry Quality': df['entry_quality_score'],
        'Price': df['price'].apply(lambda x: f"${x:.2f}"),
        
        # ===== CRITICAL COMPONENTS =====
        'Sector': df['sector'],
        'Group RS': df['group_rs'].apply(lambda x: f"{x:.1f}" if x else "-"),
        'Market': df['market_regime'],
        
        # Stage & EPS
        'Stage': df['stage_name'],
        'EPS Accel': df['eps_accelerating'].apply(lambda x: '✓' if x else '✗'),
        
        # Accumulation
        'OBV': df['obv_trend'],
        
        # Fundamentals
        'EPS%': df['eps_growth'].apply(lambda x: f"{x:+.1f}%" if x else "-"),
        'Rev%': df['revenue_growth'].apply(lambda x: f"{x:+.1f}%" if x else "-"),
        'ROE%': df['roe'].apply(lambda x: f"{x:.1f}%" if x else "-"),
        
        # Volume
        'Vol Ratio': df['volume_ratio'].apply(lambda x: f"{x:.2f}x"),
        'Pocket Pivot': df['pocket_pivot'].apply(lambda x: '✓' if x else '✗'),
        
        # Base Pattern
        'Base': df['base_pattern'],
        'Base Weeks': df['base_weeks'].apply(lambda x: f"{x:.1f}w" if x > 0 else "-"),
        
        # Price Position
        '% from High': df['pct_from_high'].apply(lambda x: f"{x:+.1f}%"),
        '% from Low': df['pct_from_low'].apply(lambda x: f"{x:+.1f}%"),
        
        # VCP
        'VCP Stage': df['vcp_stage'],
        
        # Risk & Targets
        'Stop Loss': df['stop_loss'].apply(lambda x: f"${x:.2f}"),
        'Risk%': df['stop_distance_pct'].apply(lambda x: f"{x:.1f}%"),
        'Target': df['target_conservative'].apply(lambda x: f"${x:.2f}" if x else "-"),
        
        # Original Criteria (Compact)
        'RP': df['rp'].apply(lambda x: f"{x:.1f}" if x else "N/A"),
    })
    
    # Apply color coding
    def color_score(val):
        score = int(val)
        # Cap score at max COLOR_PALETTE index to avoid IndexError
        color_index = min(score, len(COLOR_PALETTE) - 1)
        color = COLOR_PALETTE[color_index]
        return f'background-color: {color}; color: white; font-weight: bold'
    
    def color_entry_quality(val):
        score = int(val)
        if score >= 80:
            return 'background-color: #00CC00; color: white; font-weight: bold'
        elif score >= 60:
            return 'background-color: #66B2FF; color: white; font-weight: bold'
        elif score >= 40:
            return 'background-color: #FFD966; color: black; font-weight: bold'
        else:
            return 'background-color: #FF4D1A; color: white; font-weight: bold'
    
    def color_stage(val):
        if 'Stage 2' in val:
            return 'background-color: #00CC00; color: white; font-weight: bold'
        elif 'Stage 1' in val:
            return 'background-color: #FFD966; color: black; font-weight: bold'
        elif 'Stage 4' in val:
            return 'background-color: #CC0000; color: white; font-weight: bold'
        return ''
    
    def color_market_regime(val):
        if 'Bull Confirmed' in val:
            return 'background-color: #00CC00; color: white; font-weight: bold'
        elif 'Bull Tentative' in val:
            return 'background-color: #66B2FF; color: white; font-weight: bold'
        elif 'Correction' in val:
            return 'background-color: #FFD966; color: black; font-weight: bold'
        elif 'Bear' in val:
            return 'background-color: #CC0000; color: white; font-weight: bold'
        return ''
    
    def color_obv(val):
        if 'Strong Accumulation' in val:
            return 'background-color: #00CC00; color: white; font-weight: bold'
        elif 'Accumulation' in val:
            return 'background-color: #66B2FF; color: white; font-weight: bold'
        elif 'Distribution' in val:
            return 'background-color: #FF4D1A; color: white; font-weight: bold'
        return ''
    
    def color_group_rs(val):
        if val == '-':
            return ''
        score = float(val)
        if score >= 80:
            return 'background-color: #00CC00; color: white; font-weight: bold'
        elif score >= 70:
            return 'background-color: #66B2FF; color: white; font-weight: bold'
        elif score >= 50:
            return 'background-color: #FFD966; color: black; font-weight: bold'
        return ''
        
    def color_vcp(val):
        if val == 'Breakout':
            return 'background-color: #00F2FE; color: black; font-weight: bold'
        elif val == 'Ready':
            return 'background-color: #00CC00; color: white; font-weight: bold'
        elif val == 'Contracting':
            return 'background-color: #FFD966; color: black; font-weight: bold'
        elif val == 'Extended':
            return 'background-color: #CC0000; color: white; font-weight: bold'
        return ''
    
    styled_df = display_df.style\
        .map(color_score, subset=['Score'])\
        .map(color_entry_quality, subset=['Entry Quality'])\
        .map(color_stage, subset=['Stage'])\
        .map(color_market_regime, subset=['Market'])\
        .map(color_group_rs, subset=['Group RS'])\
        .map(color_obv, subset=['OBV'])\
        .map(color_vcp, subset=['VCP Stage'])
    
    st.dataframe(styled_df, use_container_width=True, height=600, hide_index=True)
    
    # Enhanced Summary with Critical Components
    col1, col2, col3, col4, col5, col6 = st.columns(6)
    with col1:
        st.metric("Total Scanned", len(df))
    with col2:
        perfect_score = len(df[df['score'] == 10])
        st.metric("Perfect 10/10", perfect_score)
    with col3:
        high_quality = len(df[df['entry_quality_score'] >= 70])
        st.metric("Entry Quality ≥70", high_quality)
    with col4:
        stage2_stocks = len(df[df['stage'] == 2])
        st.metric("Stage 2 Stocks", stage2_stocks)
    with col5:
        eps_accelerating = len(df[df['eps_accelerating'] == True])
        st.metric("EPS Accelerating", eps_accelerating)
    with col6:
        accumulation = len(df[df['obv_trend'].str.contains('Accumulation', na=False)])
        st.metric("Accumulation", accumulation)

# Main UI
st.title("📈 Minervini Scanner - Automated Dashboard")

# Create tabs
tab1, tab2, tab3, tab4 = st.tabs(["🔍 Manual Scan", "🤖 Automation", "📊 Alert History", "⚙️ Settings"])

# TAB 1: Manual Scan (Original functionality)
with tab1:
    st.header("Manual Stock Scanner")
    
    col1, col2 = st.columns([1, 3])
    
    with col1:
        st.subheader("Stock Universe")
        list_type = st.radio(
            "Select stock list:",
            [
                "Custom List", 
                "S&P 500", 
                "NASDAQ 100", 
                "Russell 2000",
                "Technology Sector",
                "Healthcare Sector",
                "Financial Sector",
                "Energy Sector",
                "Consumer Sector",
                "Industrial Sector",
                "Quick Test (5 stocks)"
            ],
            key="manual_list_type"
        )
        
        if list_type == "Custom List":
            ticker_input = st.text_area(
                "Enter tickers (comma-separated):",
                value=st.session_state.get("manual_ticker_input_val", ""),
                height=100,
                placeholder="e.g. PYPL, AAPL, MSFT, NVDA",
                key="manual_ticker_input"
            )
            # Save to a separate session state key so it persists across reruns
            st.session_state["manual_ticker_input_val"] = ticker_input
            tickers = [t.strip().upper() for t in ticker_input.split(',') if t.strip()]
            if not tickers:
                st.caption("⬆️ Enter stock tickers above, then click **Scan Stocks**")
        elif list_type == "Quick Test (5 stocks)":
            tickers = ['AAPL', 'MSFT', 'NVDA', 'GOOGL', 'TSLA']
        elif list_type == "S&P 500":
            tickers = [
                "MMM", "AOS", "ABT", "ABBV", "ACN", "ADBE", "AMD", "AES", "AFL", "A", "APD", "ABNB", "AKAM", "ALB", "ARE", "ALGN", "ALLE", "LNT", "ALL", "GOOGL", "GOOG", "MO", "AMZN", "AMCR", "AEE", "AEP", "AXP", "AIG", "AMT", "AWK", "AMP", "AME", "AMGN", "APH", "ADI", "AON", "APA", "APO", "AAPL", "AMAT", "APTV", "ACGL", "ADM", "ANET", "AJG", "AIZ", "T", "ATO", "ADSK", "ADP", "AZO", "AVB", "AVY", "AXON", "BKR", "BALL", "BAC", "BAX", "BDX", "BRK-B", "BBY", "TECH", "BIIB", "BLK", "BX", "SQ", "BK", "BA", "BKNG", "BSX", "BMY", "AVGO", "BR", "BRO", "BF-B", "BLDR", "BG", "BXP", "CHRW", "CDNS", "CZR", "CPT", "CPB", "COF", "CAH", "KMX", "CCL", "CARR", "CAT", "CBOE", "CBRE", "CDW", "COR", "CNC", "CNP", "CF", "CRL", "SCHW", "CHTR", "CVX", "CMG", "CB", "CHD", "CI", "CINF", "CTAS", "CSCO", "C", "CFG", "CLX", "CME", "CMS", "KO", "CTSH", "COIN", "CL", "CMCSA", "CAG", "COP", "ED", "STZ", "CEG", "COO", "CPRT", "GLW", "CPAY", "CTVA", "CSGP", "COST", "CTRA", "CRWD", "CCI", "CSX", "CMI", "CVS", "DHR", "DRI", "DDOG", "DVA", "DAY", "DECK", "DE", "DELL", "DAL", "DVN", "DXCM", "FANG", "DLR", "DG", "DLTR", "D", "DPZ", "DASH", "DOV", "DOW", "DHI", "DTE", "DUK", "DD", "EMN", "ETN", "EBAY", "ECL", "EIX", "EW", "EA", "ELV", "EMR", "ENPH", "ETR", "EOG", "EPAM", "EQT", "EFX", "EQIX", "EQR", "ERIE", "ESS", "EL", "EG", "EVRG", "ES", "EXC", "EXE", "EXPE", "EXPD", "EXR", "XOM", "FFIV", "FDS", "FICO", "FAST", "FRT", "FDX", "FIS", "FITB", "FSLR", "FE", "FI", "F", "FTNT", "FTV", "FOXA", "FOX", "BEN", "FCX", "GRMN", "IT", "GE", "GEHC", "GEV", "GEN", "GNRC", "GD", "GIS", "GM", "GPC", "GILD", "GPN", "GL", "GDDY", "GS", "HAL", "HIG", "HAS", "HCA", "DOC", "HSIC", "HSY", "HPE", "HLT", "HOLX", "HD", "HON", "HRL", "HST", "HWM", "HPQ", "HUBB", "HUM", "HBAN", "HII", "IBM", "IEX", "IDXX", "ITW", "INCY", "IR", "PODD", "INTC", "ICE", "IFF", "IP", "IPG", "INTU", "ISRG", "IVZ", "INVH", "IQV", "IRM", "JBHT", "JBL", "JKHY", "J", "JNJ", "JCI", "JPM", "K", "KVUE", "KDP", "KEY", "KEYS", "KMB", "KIM", "KMI", "KKR", "KLAC", "KHC", "KR", "LHX", "LH", "LRCX", "LW", "LVS", "LDOS", "LEN", "LII", "LLY", "LIN", "LYV", "LKQ", "LMT", "L", "LOW", "LULU", "LYB", "MTB", "MPC", "MKTX", "MAR", "MMC", "MLM", "MAS", "MA", "MTCH", "MKC", "MCD", "MCK", "MDT", "MRK", "META", "MET", "MTD", "MGM", "MCHP", "MU", "MSFT", "MAA", "MRNA", "MHK", "MOH", "TAP", "MDLZ", "MPWR", "MNST", "MCO", "MS", "MOS", "MSI", "MSCI", "NDAQ", "NTAP", "NFLX", "NEM", "NWSA", "NWS", "NEE", "NKE", "NI", "NDSN", "NSC", "NTRS", "NOC", "NCLH", "NRG", "NUE", "NVDA", "NVR", "NXPI", "ORLY", "OXY", "ODFL", "OMC", "ON", "OKE", "ORCL", "OTIS", "PCAR", "PKG", "PLTR", "PANW", "PARA", "PH", "PAYX", "PAYC", "PYPL", "PNR", "PEP", "PFE", "PCG", "PM", "PSX", "PNW", "PNC", "POOL", "PPG", "PPL", "PFG", "PG", "PGR", "PLD", "PRU", "PEG", "PTC", "PSA", "PHM", "PWR", "QCOM", "DGX", "RL", "RJF", "RTX", "O", "REG", "REGN", "RF", "RSG", "RMD", "RVTY", "ROK", "ROL", "ROP", "ROST", "RCL", "SPGI", "CRM", "SBAC", "SLB", "STX", "SRE", "NOW", "SHW", "SPG", "SWKS", "SJM", "SW", "SNA", "SOLV", "SO", "LUV", "SWK", "SBUX", "STT", "STLD", "STE", "SYK", "SMCI", "SYF", "SNPS", "SYY", "TMUS", "TROW", "TTWO", "TPR", "TRGP", "TGT", "TEL", "TDY", "TER", "TSLA", "TXN", "TPL", "TXT", "TMO", "TJX", "TKO", "TTD", "TSCO", "TT", "TDG", "TRV", "TRMB", "TFC", "TYL", "TSN", "USB", "UBER", "UDR", "ULTA", "UNP", "UAL", "UPS", "URI", "UNH", "UHS", "VLO", "VTR", "VLTO", "VRSN", "VRSK", "VZ", "VRTX", "VTRS", "VICI", "V", "VST", "VMC", "WRB", "GWW", "WAB", "WBA", "WMT", "DIS", "WBD", "WM", "WAT", "WEC", "WFC", "WELL", "WST", "WDC", "WY", "WSM", "WMB", "WTW", "WDAY", "WYNN", "XEL", "XYL", "YUM", "ZBRA", "ZBH", "ZTS"
            ]
        elif list_type == "NASDAQ 100":
            tickers = [
                "AAPL", "MSFT", "GOOGL", "GOOG", "AMZN", "NVDA", "META", "TSLA", "AVGO", "COST",
                "PEP", "CSCO", "TMUS", "ADBE", "TXN", "CMCSA", "AMD", "NFLX", "QCOM", "INTC",
                "AMGN", "HON", "INTU", "AMAT", "BKNG", "SBUX", "GILD", "ISRG", "MDLZ", "ADP",
                "LRCX", "REGN", "VRTX", "ADI", "MELI", "PANW", "SNPS", "KLAC", "CDNS", "CHTR",
                "MAR", "CSX", "ORLY", "MNST", "CTAS", "FTNT", "WDAY", "KDP", "AEP", "NXPI",
                "ODFL", "PCAR", "PAYX", "MCHP", "CPRT", "ROST", "MRVL", "LULU", "IDXX", "DXCM",
                "EXC", "KHC", "FAST", "BIIB", "XEL", "EA", "CTSH", "WBA", "DLTR", "ILMN",
                "VRSK", "CSGP", "BKR", "GFS", "CEG", "GEHC", "TEAM", "DDOG", "ZS", "CRWD",
                "TTD", "ANSS", "PDD", "JD", "BIDU", "NTES", "SIRI", "LCID", "RIVN", "ZM",
                "EBAY", "ALGN", "ENPH", "FSLR", "FANG", "ON", "MDB", "WBD", "ARM", "CART"
            ]
        else:  # Russell 2000
            tickers = [
                "BE", "CRDO", "KTOS", "FN", "HL", "SATS", "CDE", "NXT", "IONQ", "GH", "RMBS", "BBIO", "AVAV", "STRL", "DY", "SPXC", "APLD", "AEIS", "TTMI", "ENSG", "GTLS", "MDGL", "OKLO", "UMBF", "UEC", "ARWR", "LUMN", "IDCC", "CMC", "ONB", "COMP", "RNA", "QBTS", "PRIM", "WTS", "CTRE", "MOGA", "JBTM", "AHR", "ORA", "PRAX", "SITM", "MOD", "AXSM", "JXN", "SANM", "CYTK", "FLR", "RGTI", "HQY", "ZWS", "EAT", "CADE", "SMTC", "KRYS", "FSS", "IBP", "CWAN", "ENS", "FCFS", "PL", "GKOS", "CWST", "GATX", "JOBY", "TRNO", "GBCI", "PIPR", "PCVX", "RIOT", "HIMS", "MIR", "CIFR", "VLY", "TXNM", "UFPI", "EPRT", "TMHC", "HUT", "ESNT", "PTCT", "UBSI", "RHP", "HWC", "ESE", "CORZ", "FORM", "POR", "SSRM", "OPCH", "AUB", "BIPC", "RYTM", "ACA", "VSAT", "BOOT", "UUUU", "HOMB", "SWX", "MMS", "BKH", "ALKS", "BCPC", "ABCB", "COGT", "SNEX", "NUVL", "LMND", "BCO", "MRCY", "GVA", "ROAD", "LEU", "STEP", "CRNX", "CSW", "HRI", "KRG", "AX", "ACHR", "NPO", "NOVT", "MATX", "IRTC", "SR", "RDNT", "NJR", "SIGI", "CNR", "CVCO", "AROC", "GPI", "BMI", "SKY", "AGX", "QLYS", "VSEC", "MTH", "MMSI", "PTGX", "HCC", "CNX", "OGS", "CRSP", "ATMU", "ABG", "PLXS", "ACIW", "WULF", "TMDX", "RUN", "EOSE", "BDC", "RIG", "SLAB", "VIAV", "ANF", "MAC", "LNTH", "ASB", "PECO", "EBC", "ITRI", "RDN", "TCBI", "OSIS", "MGY", "TGTX", "NE", "SBRA", "BTU", "MC", "LTH", "LAUR", "PFSI", "REZI", "PI", "BTSG", "IESC", "FTDR", "TDS", "MUR", "URBN", "FFIN", "FOLD", "PATK", "POWL", "INDV", "HASI", "STNE", "MWA", "NWE", "SFBS", "UCB", "DOCN", "ATGE", "PJT", "AIR", "KYMR", "WK", "IRT", "QTWO", "MIRM", "CNO", "INDB", "SXT", "CVLT", "SKYW", "FLG", "VISN", "VRNS", "KNF", "MARA", "GLNG", "TEX", "MYRG", "VSCO", "WHD", "UPST", "ADMA", "FELE", "GRAL", "IBOC", "CBT", "RUSHA", "ENVA", "LGND", "ZETA", "CELC", "VICR", "KAI", "EXPO", "AEO", "PRM", "BOX", "SOUN", "FULT", "NHI", "GHC", "CRC", "OUT", "CALM", "CLSK", "SKT", "RNST", "VAL", "KBH", "PSMT", "SIG", "AZZ", "ICUI", "SRRK", "ASO", "BKU", "WSFS", "KFY", "NG", "ALHC", "PII", "DAN", "FBP", "TPC", "LBRT", "LCII", "SPSC", "BNL", "LIVN", "CDP", "KGS", "DORM", "SHAK", "FIBK", "AVNT", "WSBC", "OTTR", "CALX", "CATY", "MZTI", "MHO", "AVA", "PCH", "SYNA", "REVG", "GNW", "CBU", "HAE", "ACAD", "KTB", "SLG", "BGC", "HP", "FUL", "GSAT", "VRRM", "PLMR", "XENE", "OPLN", "SHOO", "GFF", "PBH", "TDW", "CSTM", "BXMT", "WAY", "VCYT", "BCC", "VCTR", "GPOR", "LRN", "OII", "CGON", "UNF", "TGNA", "NMIH", "HNI", "BOH", "TERN", "BKD", "HWKN", "TBBK", "PPTA", "KLIC", "RRR", "YOU", "AAP", "ITGR", "SBCF", "WDFC", "CPK", "OSCR", "BEAM", "SXI", "LXP", "GTX", "SFNC", "ARQT", "HURN", "MGEE", "ADPT", "HUBG", "FFBC", "XMTR", "ACLS", "CARG", "DNLI", "CPRI", "TPH", "APAM", "ABM", "AWR", "APGE", "IDYA", "MTRN", "PBF", "CPRX", "MGRC", "BL", "TENB", "DNOW", "APLE", "DBRG", "LQDA", "ACMR", "PLUG", "HGV", "STNG", "AMBA", "TOWN", "SPHR", "WRBY", "HE", "DIOD", "BBAI", "VRDN", "NATL", "TARS", "SUPN", "CAKE", "PRVA", "CWT", "PHIN", "GT", "KMT", "AKR", "COCO", "UPWK", "GOLF", "BANC", "VERA", "CVBF", "PTEN", "AMR", "WAFD", "VC", "NMRK", "POWI", "CUBI", "TWST", "PFS", "CENX", "CON", "JOE", "UE", "FCPT", "TVTX", "NSIT", "BBT", "SDRL", "SMR", "NGVT", "TRMK", "ATRO", "MSGE", "PRK", "IMNM", "CNK", "FBK", "LC", "TXG", "ATKR", "RXO", "CC", "AGYS", "UNFI", "RELY", "ACLX", "OI", "ALRM", "FRSH", "CHEF", "MCY", "PTON", "CURB", "NOG", "FBNC", "IVT", "INSW", "USAR", "OMCL", "SYRE", "BANF", "QUBT", "SEI", "PLUS", "FRME", "NBTB", "AAOI", "TRN", "CSGS", "CWK", "HI", "BELFB", "VSH", "DYN", "NEOG", "CTRI", "SM", "LUNR", "GEO", "BANR", "CRGY", "HLIO", "NTB", "ASGN", "MRX", "BUSE", "PAGS", "PRDO", "DX", "GRBK", "EFSC", "MGNI", "TPB", "AMRX", "MTX", "INTA", "EPAC", "TIC", "CECO", "WD", "BLKB", "BULL", "LASR", "BRZE", "ARR", "GENI", "CASH", "KWR", "EYE", "IE", "KN", "IRON", "UCTT", "WT", "PLAB", "OCUL", "ADEA", "SLNO", "ARCB", "ANDE", "NTCT", "BUR", "CRVL", "KALU", "ALG", "EWTX", "CALY", "CXW", "WERN", "LION", "STRA", "EXTR", "DRH", "CBZ", "NRIX", "KSS", "OSW", "IOSP", "ADUS", "AVDL", "VECO", "NIC", "NWN", "WLDN", "EVTC", "GNL", "IMVT", "ARDX", "STC", "HMN", "UFPT", "HLMN", "FCF", "ATRC", "GEF", "NWBI", "DAVE", "QDEL", "LGN", "WGS", "VCEL", "FLNC", "ERAS", "PAYO", "TNET", "CNS", "DHT", "ADNT", "PGNY", "SNDX", "TILE", "SMPL", "INOD", "AVPT", "RCUS", "ATEC", "NHC", "SONO", "SYBT", "MD", "PRGS", "IPAR", "ROG", "BATRK", "BHE", "LMAT", "PARR", "RXRX", "OFG", "AORT", "IBRX", "KNTK", "HLF", "AUPH", "SLVM", "BFH", "ARRY", "DBD", "BWIN", "HTO", "ICFI", "CLDX", "DK", "MNKD", "WOR", "FUN", "AIN", "CRK", "CHCO", "DXPE", "YELP", "CCS", "PRCT", "AZTA", "HRMY", "HCI"
            ]
        
        # ===== SECTOR-SPECIFIC LISTS =====
        
        if list_type == "Technology Sector":
            tickers = [
                # Mega Cap Tech
                "AAPL", "MSFT", "NVDA", "GOOGL", "GOOG", "META", "TSLA", "AVGO", "ORCL", "ADBE",
                # Large Cap Tech
                "CRM", "AMD", "CSCO", "ACN", "INTC", "TXN", "QCOM", "INTU", "AMAT", "NOW",
                "PLTR", "PANW", "MU", "ADI", "LRCX", "KLAC", "SNPS", "CDNS", "MRVL", "NXPI",
                # Software
                "WDAY", "TEAM", "DDOG", "ZS", "CRWD", "SNOW", "NET", "FTNT", "OKTA", "HUBS",
                "DKNG", "RBLX", "U", "PATH", "S", "BILL", "ZI", "DOCN", "FROG", "GTLB",
                # Semiconductors
                "ASML", "TSM", "ARM", "ON", "MPWR", "MCHP", "SWKS", "QRVO", "SLAB", "DIOD",
                "WOLF", "CRUS", "SITM", "SMTC", "AMBA", "ALGM", "RMBS", "AOSL", "UCTT", "FORM",
                # Cloud/SaaS
                "TWLO", "MDB", "ESTC", "CFLT", "GTLB", "MNDY", "IOT", "NCNO", "ASAN", "ZM",
                # Cybersecurity
                "S", "TENB", "QLYS", "VRNS", "CYBR", "CHKP", "FFIV", "AKAM", "RBRK", "RPD",
                # Hardware/Devices
                "DELL", "HPQ", "NTAP", "PSTG", "WDC", "STX", "SMCI", "IONQ", "RGTI", "QUBT",
                # IT Services
                "IBM", "CTSH", "LDOS", "GDDY", "TWLO", "RNG", "SAIC", "CACI", "BAH", "CWAN",
                # Emerging Tech
                "PLTR", "AI", "BBAI", "SOUN", "SYNA", "CEVA", "QBTS", "IONQ", "LUNR", "RKLB"
            ]
        
        elif list_type == "Healthcare Sector":
            tickers = [
                # Pharma Giants
                "LLY", "NVO", "JNJ", "UNH", "ABBV", "MRK", "PFE", "TMO", "ABT", "DHR",
                # Biotech Large Cap
                "AMGN", "GILD", "VRTX", "REGN", "BIIB", "MRNA", "ALNY", "BMRN", "SGEN", "NBIX",
                # Medical Devices
                "ISRG", "EW", "SYK", "BSX", "MDT", "ZBH", "HOLX", "DXCM", "PODD", "ALGN",
                "TMDX", "NARI", "ATRC", "ATEC", "NVCR", "OMCL", "ICUI", "NVST", "AXNX", "TNDM",
                # Biotech Mid/Small Cap
                "CRSP", "NTLA", "EDIT", "BEAM", "VERV", "BLUE", "FATE", "SGMO", "CRBU", "DTIL",
                "RXRX", "SDGR", "RVMD", "ARWR", "IONS", "AKRO", "FOLD", "RLAY", "RVNC", "CGON",
                # Specialty Pharma
                "JAZZ", "HALO", "PTCT", "ARVN", "IMVT", "KRYS", "PRAX", "AXSM", "ACAD", "ITCI",
                # Diagnostics
                "ILMN", "EXAS", "QDEL", "VCYT", "NVTA", "PACB", "ONT", "CDNA", "ADPT", "NTRA",
                # Healthcare Services
                "CVS", "CI", "HUM", "ELV", "CNC", "MOH", "OSCR", "ALHC", "ENSG", "ACHC",
                # Life Sciences Tools
                "A", "CTLT", "MTD", "PKI", "BIO", "TECH", "MEDP", "NEOG", "CODX", "BNGO",
                # Emerging Biotech
                "SANA", "VERX", "KYMR", "CGEM", "IOVA", "TERN", "TVTX", "NUVL", "TGTX", "IDYA"
            ]
        
        elif list_type == "Financial Sector":
            tickers = [
                # Mega Banks
                "JPM", "BAC", "WFC", "C", "GS", "MS", "BLK", "SCHW", "USB", "PNC",
                # Regional Banks
                "TFC", "FRC", "CFG", "KEY", "FITB", "HBAN", "RF", "MTB", "ZION", "CMA",
                "UMBF", "ONB", "GBCI", "UBSI", "HOMB", "ABCB", "CADE", "VLY", "AUB", "FFIN",
                "TCBI", "WAFD", "CUBI", "WSFS", "BANC", "CVBF", "WAFD", "BANR", "EFSC", "FBNC",
                # Insurance
                "BRK.B", "PGR", "CB", "TRV", "ALL", "AIG", "MET", "PRU", "AFL", "AJG",
                "HIG", "CNA", "RNR", "CINF", "WRB", "SIGI", "KNSL", "RYAN", "BRP", "JRVR",
                # Asset Management
                "APO", "KKR", "ARES", "CG", "BX", "TROW", "BEN", "IVZ", "APAM", "PJT",
                # Fintech
                "V", "MA", "PYPL", "SQ", "COIN", "SOFI", "AFRM", "UPST", "LC", "NU",
                "PAYO", "STNE", "PAGS", "DAVE", "RELY", "BTSG", "FOUR", "NCNO", "BILL", "FLYW",
                # REITs
                "PLD", "AMT", "EQIX", "PSA", "DLR", "O", "WELL", "SPG", "AVB", "EQR",
                "CTRE", "KRG", "MAC", "IRT", "EPRT", "SBRA", "NHI", "LXP", "FCPT", "OUT",
                # Crypto/Blockchain
                "MARA", "RIOT", "CLSK", "HUT", "CIFR", "WULF", "CORZ", "BTBT", "BITF", "IREN"
            ]
        
        elif list_type == "Energy Sector":
            tickers = [
                # Oil & Gas Majors
                "XOM", "CVX", "COP", "EOG", "SLB", "MPC", "PSX", "VLO", "OXY", "HES",
                # E&P Companies
                "DVN", "FANG", "MRO", "APA", "CNX", "MUR", "MGY", "CRC", "NOG", "GPOR",
                "AROC", "SM", "VTLE", "CTRA", "PR", "RRC", "MTDR", "CRGY", "REI", "TALO",
                # Oil Services
                "HAL", "BKR", "FTI", "NOV", "CHX", "LBRT", "PTEN", "HP", "WHD", "WTTR",
                # Uranium/Nuclear
                "CCJ", "UEC", "UUUU", "DNN", "URG", "URNM", "LEU", "SMR", "OKLO", "NXE",
                # Renewable Energy
                "ENPH", "SEDG", "RUN", "NOVA", "ARRY", "CSIQ", "JKS", "MAXN", "SHLS", "EOSE",
                "PLUG", "BE", "FCEL", "BLDP", "CLNE", "HYZN", "NKLA", "HYLN", "BLNK", "CHPT",
                # Natural Gas
                "EQT", "AR", "RRC", "CTRA", "CNX", "MTDR", "SM", "PR", "GPOR", "VTLE",
                # Midstream/Pipeline
                "EPD", "ET", "WMB", "OKE", "KMI", "MPLX", "PAA", "AM", "ENLC", "HESM",
                # Coal/Alternative
                "BTU", "ARCH", "CEIX", "AMR", "ARLP", "METC", "CTRA", "TELL", "GLNG", "LNG"
            ]
        
        elif list_type == "Consumer Sector":
            tickers = [
                # Retail Giants
                "AMZN", "WMT", "COST", "HD", "TGT", "LOW", "TJX", "ROST", "DG", "DLTR",
                # E-Commerce
                "SHOP", "EBAY", "ETSY", "W", "CHWY", "FTCH", "REAL", "APRN", "PRTS", "GRPN",
                # Restaurants
                "MCD", "SBUX", "CMG", "YUM", "QSR", "DPZ", "WEN", "JACK", "SHAK", "CAKE",
                "EAT", "DENN", "TXRH", "BLMN", "DIN", "BJRI", "CBRL", "RRGB", "PLAY", "NDLS",
                # Apparel/Fashion
                "NKE", "LULU", "DECK", "CROX", "SKX", "UAA", "VFC", "PVH", "RL", "CPRI",
                "ANF", "AEO", "URBN", "BOOT", "SHOO", "ONON", "BIRK", "CLAR", "VSCO", "GOOS",
                # Consumer Goods
                "PG", "KO", "PEP", "PM", "MDLZ", "CL", "KMB", "GIS", "K", "CPB",
                # Auto/Vehicles
                "TSLA", "F", "GM", "RIVN", "LCID", "NKLA", "FSR", "GOEV", "RIDE", "WKHS",
                # Home Goods
                "WHR", "LEN", "DHI", "PHM", "NVR", "TOL", "KBH", "MTH", "MHO", "TMHC",
                # Luxury/Discretionary
                "LVMUY", "MC", "RMS", "CFR", "RL", "CPRI", "TPR", "COH", "KATE", "FOSL"
            ]
        
        elif list_type == "Industrial Sector":
            tickers = [
                # Aerospace/Defense
                "BA", "RTX", "LMT", "GD", "NOC", "HWM", "TDG", "LHX", "TXT", "HII",
                "AVAV", "KTOS", "IRDM", "LUNR", "RKLB", "ACHR", "JOBY", "LILM", "EVTL", "BLDE",
                # Machinery/Equipment
                "CAT", "DE", "CMI", "EMR", "ETN", "ITW", "PH", "ROK", "DOV", "XYL",
                "POWL", "SPXC", "ESE", "ATRO", "TRMK", "GTLS", "ENSG", "IESC", "MWA", "MYRG",
                # Transportation
                "UPS", "FDX", "UBER", "LYFT", "DASH", "JBHT", "ODFL", "XPO", "RXO", "CHRW",
                "MATX", "GATX", "SAIA", "ARCB", "WERN", "KNX", "HTLD", "CVLG", "MRTN", "PTSI",
                # Construction
                "FLR", "JCI", "CARR", "BLDR", "BECN", "IBP", "ROAD", "STRL", "DY", "PRIM",
                # Electrical Equipment
                "TSLA", "ENPH", "SEDG", "GNRC", "AYI", "HUBB", "ATKR", "POWL", "AEIS", "VICR",
                # Industrial Conglomerates
                "GE", "HON", "MMM", "DHR", "ITW", "EMR", "ROK", "AME", "ROP", "IEX",
                # Waste/Environmental
                "WM", "RSG", "WCN", "CWST", "CLH", "MEG", "GFL", "CVCO", "PECO", "HASI"
            ]
        
        st.info(f"Selected {len(tickers)} stocks from {list_type}")
        
        
        st.subheader("📊 Filters")
        
        # Basic Score Filter
        min_score = st.slider("Minimum Score", 0, 10, 5, key="manual_min_score", 
                             help="Lower this to 3-5 to see more stocks. Score 7+ is very strict!")
        
        # Clear Filters Button
        col_clear1, col_clear2 = st.columns([1, 3])
        with col_clear1:
            if st.button("🔄 Clear All Filters", key="clear_filters_btn"):
                st.session_state.force_reset_filters = True
                st.rerun()
        with col_clear2:
            st.caption(f"💡 Tip: If no stocks appear, click 'Clear All Filters' to reset (Reset count: {st.session_state.filter_reset_counter})")
        
        # Advanced Filters (Expandable)
        with st.expander("🎯 Advanced Filters", expanded=False):
            # Initialize all filter variables with explicit defaults
            # This ensures filters don't persist incorrectly
            if 'filters_initialized' not in st.session_state:
                st.session_state.filters_initialized = True
            st.markdown("**Entry Quality**")
            min_entry_quality = st.slider("Min Entry Quality Score", 0, 100, 0, key="min_entry_quality")
            
            st.markdown("**Stage Analysis**")
            stage_filter = st.multiselect(
                "Market Stage",
                ["Stage 1 (Basing)", "Stage 2 (Advancing)", "Stage 3 (Topping)", "Stage 4 (Declining)", "Unknown"],
                default=[],  # Empty = show all stages
                key="stage_filter",
                help="Leave empty to show all stages"
            )
            
            st.markdown("**Fundamentals**")
            col_f1, col_f2 = st.columns(2)
            with col_f1:
                require_eps_growth = st.checkbox("EPS Growth ≥25%", value=False, key="require_eps")
                require_revenue_growth = st.checkbox("Revenue Growth ≥25%", value=False, key="require_revenue")
                require_eps_accelerating = st.checkbox("EPS Accelerating", value=False, key="require_eps_accel")
            with col_f2:
                require_roe = st.checkbox("ROE ≥17%", value=False, key="require_roe")
                require_strong_fundamentals = st.checkbox("All Fundamentals Strong", value=False, key="require_all_fundamentals")
            
            st.markdown("**Industry/Sector Strength**")
            col_g1, col_g2 = st.columns(2)
            with col_g1:
                min_group_rs = st.slider("Min Group RS", 0, 100, 0, key="min_group_rs", help="Relative strength vs sector")
            with col_g2:
                sector_filter = st.multiselect(
                    "Sectors",
                    ["Technology", "Healthcare", "Financial Services", "Consumer Cyclical", "Industrials", "Energy", "Utilities", "Real Estate", "Materials", "Communication Services"],
                    default=[],
                    key="sector_filter",
                    help="Leave empty for all sectors"
                )
            
            st.markdown("**Market Timing**")
            market_regime_filter = st.multiselect(
                "Market Regime",
                ["Bull Confirmed", "Bull Tentative", "Correction", "Bear Market"],
                default=[],
                key="market_regime_filter",
                help="Leave empty for all market conditions"
            )
            
            st.markdown("**Accumulation/Distribution**")
            obv_filter = st.multiselect(
                "OBV Trend",
                ["Strong Accumulation", "Accumulation", "Neutral", "Distribution"],
                default=[],
                key="obv_filter",
                help="Leave empty for all OBV trends"
            )
            
            st.markdown("**VCP & Base Pattern**")
            col_v1, col_v2 = st.columns(2)
            with col_v1:
                vcp_filter = st.multiselect(
                    "VCP Stage",
                    ["Breakout", "Ready", "Contracting", "Extended", "-"],
                    default=[],
                    key="vcp_filter"
                )
            with col_v2:
                require_base = st.checkbox("Require Base Pattern", value=False, key="require_base")
                min_base_weeks = st.number_input("Min Base Weeks", 0, 20, 0, key="min_base_weeks")
            
            st.markdown("**Volume**")
            col_vol1, col_vol2 = st.columns(2)
            with col_vol1:
                require_breakout_volume = st.checkbox("Breakout Volume (≥1.4x)", value=False, key="require_breakout_vol")
            with col_vol2:
                require_pocket_pivot = st.checkbox("Pocket Pivot", value=False, key="require_pocket_pivot")
        
        scan_button = st.button("🔍 Scan Stocks", type="primary", use_container_width=True, key="manual_scan_button")
        
        # Show active filters summary
        active_filters = []
        if min_score > 0:
            active_filters.append(f"Score ≥{min_score}")
        if min_entry_quality > 0:
            active_filters.append(f"Entry Quality ≥{min_entry_quality}")
        if stage_filter:
            active_filters.append(f"Stages: {', '.join(stage_filter)}")
        if require_eps_growth:
            active_filters.append("EPS ≥25%")
        if require_revenue_growth:
            active_filters.append("Revenue ≥25%")
        if require_roe:
            active_filters.append("ROE ≥17%")
        if require_strong_fundamentals:
            active_filters.append("All Fundamentals Strong")
        if require_eps_accelerating:
            active_filters.append("EPS Accelerating")
        if min_group_rs > 0:
            active_filters.append(f"Group RS ≥{min_group_rs}")
        if sector_filter:
            active_filters.append(f"Sectors: {len(sector_filter)}")
        if market_regime_filter:
            active_filters.append(f"Market: {', '.join(market_regime_filter)}")
        if obv_filter:
            active_filters.append(f"OBV: {', '.join(obv_filter)}")
        if vcp_filter:
            active_filters.append(f"VCP: {', '.join(vcp_filter)}")
        if require_base:
            active_filters.append("Require Base")
        if min_base_weeks > 0:
            active_filters.append(f"Base ≥{min_base_weeks}w")
        if require_breakout_volume:
            active_filters.append("Breakout Volume")
        if require_pocket_pivot:
            active_filters.append("Pocket Pivot")
        
        if active_filters:
            st.info(f"🔍 **Active Filters ({len(active_filters)})**: {', '.join(active_filters)}")
    
    with col2:
        if scan_button:
            if not tickers:
                st.error("Please enter at least one ticker symbol")
            else:
                st.info(f"Scanning {len(tickers)} stocks...")
                
                # DEBUG: Show actual filter values being used
                st.write("**DEBUG - Filter Values:**")
                st.write(f"- require_eps_growth: {require_eps_growth}")
                st.write(f"- require_revenue_growth: {require_revenue_growth}")
                st.write(f"- require_roe: {require_roe}")
                st.write(f"- require_strong_fundamentals: {require_strong_fundamentals}")
                st.write(f"- require_eps_accelerating: {require_eps_accelerating}")
                st.write(f"- stage_filter: {stage_filter}")
                st.write(f"- min_entry_quality: {min_entry_quality}")
                
                results = scan_stocks(tickers, max_workers=10)
                
                if results:
                    # Apply all filters
                    filtered_results = results
                    
                    # Base score filter
                    filtered_results = [r for r in filtered_results if r['score'] >= min_score]
                    
                    # Entry quality filter
                    if min_entry_quality > 0:
                        filtered_results = [r for r in filtered_results if r['entry_quality_score'] >= min_entry_quality]
                    
                    # Stage filter (only apply if user selected specific stages)
                    if stage_filter and len(stage_filter) > 0:
                        filtered_results = [r for r in filtered_results if r['stage_name'] in stage_filter]
                    
                    # Fundamental filters
                    if require_eps_growth:
                        filtered_results = [r for r in filtered_results if r['eps_growth'] and r['eps_growth'] >= 25]
                    if require_revenue_growth:
                        filtered_results = [r for r in filtered_results if r['revenue_growth'] and r['revenue_growth'] >= 25]
                    if require_roe:
                        filtered_results = [r for r in filtered_results if r['roe'] and r['roe'] >= 17]
                    if require_strong_fundamentals:
                        filtered_results = [r for r in filtered_results if r['has_strong_fundamentals']]
                    if require_eps_accelerating:
                        filtered_results = [r for r in filtered_results if r['eps_accelerating']]
                    
                    # Group/Sector filters
                    if min_group_rs > 0:
                        filtered_results = [r for r in filtered_results if r['group_rs'] and r['group_rs'] >= min_group_rs]
                    if sector_filter and len(sector_filter) > 0:
                        filtered_results = [r for r in filtered_results if r['sector'] in sector_filter]
                    
                    # Market regime filter
                    if market_regime_filter and len(market_regime_filter) > 0:
                        filtered_results = [r for r in filtered_results if r['market_regime'] in market_regime_filter]
                    
                    # OBV filter
                    if obv_filter and len(obv_filter) > 0:
                        filtered_results = [r for r in filtered_results if r['obv_trend'] in obv_filter]
                    
                    # VCP filter
                    if vcp_filter:
                        filtered_results = [r for r in filtered_results if r['vcp_stage'] in vcp_filter]
                    
                    # Base pattern filters
                    if require_base:
                        filtered_results = [r for r in filtered_results if r['has_base']]
                    if min_base_weeks > 0:
                        filtered_results = [r for r in filtered_results if r['base_weeks'] >= min_base_weeks]
                    
                    # Volume filters
                    if require_breakout_volume:
                        filtered_results = [r for r in filtered_results if r['breakout_volume']]
                    if require_pocket_pivot:
                        filtered_results = [r for r in filtered_results if r['pocket_pivot']]
                    
                    if filtered_results:
                        # Display header with count
                        st.markdown(f"### 📋 Scan Results ({len(filtered_results)} stocks)")
                        
                        # Display the grid
                        display_results(filtered_results)
                        
                        # ===== INTERACTIVE CHART VIEWER =====
                        st.markdown("---")
                        st.markdown("### 📊 Interactive Chart Viewer")
                        
                        # Chart controls
                        chart_col1, chart_col2, chart_col3 = st.columns([2, 1, 1])
                        
                        with chart_col1:
                            # Create ticker selection dropdown
                            ticker_list = [r['ticker'] for r in filtered_results]
                            selected_ticker = st.selectbox(
                                "Select ticker to view chart:",
                                options=ticker_list,
                                key="chart_ticker_select"
                            )
                        
                        with chart_col2:
                            chart_period = st.selectbox(
                                "Time Period:",
                                options=['3mo', '6mo', '1y', '2y'],
                                index=1,  # Default to 6mo
                                key="chart_period_select"
                            )
                        
                        with chart_col3:
                            show_volume = st.checkbox(
                                "Show Volume",
                                value=True,
                                key="chart_show_volume"
                            )
                        
                        # Display chart for selected ticker
                        if selected_ticker:
                            with st.spinner(f"Loading chart for {selected_ticker}..."):
                                chart_fig = generate_stock_chart(
                                    selected_ticker, 
                                    period=chart_period,
                                    include_volume=show_volume
                                )
                                
                                if chart_fig:
                                    st.plotly_chart(chart_fig, use_container_width=True)
                                    
                                    # Display key metrics for selected stock
                                    selected_stock_data = next((r for r in filtered_results if r['ticker'] == selected_ticker), None)
                                    if selected_stock_data:
                                        st.markdown(f"#### 📈 Key Metrics for {selected_ticker}")
                                        
                                        metric_cols = st.columns(6)
                                        with metric_cols[0]:
                                            st.metric("Score", f"{selected_stock_data['score']}/11")
                                        with metric_cols[1]:
                                            st.metric("Entry Quality", selected_stock_data['entry_quality_score'])
                                        with metric_cols[2]:
                                            st.metric("VCP Stage", selected_stock_data['vcp_stage'])
                                        with metric_cols[3]:
                                            st.metric("Stage", selected_stock_data['stage_name'])
                                        with metric_cols[4]:
                                            st.metric("Price", f"${selected_stock_data['price']:.2f}")
                                        with metric_cols[5]:
                                            st.metric("RP", f"{selected_stock_data['rp']:.1f}" if selected_stock_data['rp'] else "N/A")
                                else:
                                    st.error(f"Unable to generate chart for {selected_ticker}")
                        
                        st.markdown("---")
                        
                        # Export option
                        df_export = pd.DataFrame(filtered_results)
                        csv = df_export.to_csv(index=False)
                        st.download_button(
                            label="📥 Download CSV",
                            data=csv,
                            file_name=f"minervini_scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                            mime="text/csv",
                            key="manual_download_csv"
                        )
                    else:
                        st.warning(f"""
                        **No stocks found matching your criteria.**
                        
                        **Try these steps:**
                        1. **Lower Minimum Score** to 3-5 (currently: {min_score})
                        2. **Click "🔄 Clear All Filters"** to reset advanced filters
                        3. **Check Active Filters** above to see what's enabled
                        4. **Try a different sector** - some sectors have more candidates
                        
                        **Current filters active:** {len(active_filters) if active_filters else 0}
                        """)
                        
                        # Show what would help
                        if min_score >= 7:
                            st.info("💡 **Tip**: Score ≥7 is very strict. Try lowering to 5 to see more stocks.")
                else:
                    st.error("No valid results obtained from scan")
        else:
            st.info("👈 Configure settings and click 'Scan Stocks' to begin")
            
            # Show criteria legend
            st.subheader("Minervini Trend Template Criteria")
            
            leg_col1, leg_col2 = st.columns(2)
            
            with leg_col1:
                st.markdown("""
                **The 10 Criteria:**
                1. **RS≥70** - Relative Strength ≥ 70
                2. **P>50MA** - Price > SMA 50
                3. **P>150MA** - Price > SMA 150
                4. **P>200MA** - Price > SMA 200
                5. **50>150MA** - SMA 50 > SMA 150
                """)
            
            with leg_col2:
                st.markdown("""
                ** **
                6. **50>200MA** - SMA 50 > SMA 200
                7. **150>200MA** - SMA 150 > SMA 200
                8. **+30% Low** - Price 30% above 52-week low
                9. **25% High** - Price within 25% of 52-week high
                10. **200MA↑** - SMA 200 trending up
                """)
            
            # Color scale legend
            st.subheader("Score Color Scale")
            legend_cols = st.columns(11)
            for i, color in enumerate(COLOR_PALETTE):
                with legend_cols[i]:
                    st.markdown(
                        f'<div style="background-color: {color}; color: white; padding: 10px; text-align: center; border-radius: 5px; font-weight: bold;">{i}</div>',
                        unsafe_allow_html=True
                    )
                    
            # VCP Legend
            st.subheader("VCP Breakout Stages")
            vcp_cols = st.columns(4)
            
            stages = [
                ("Extended", "#CC0000", "Price >10% from base (Wait)"),
                ("Contracting", "#FFD966", "Volatility decreasing (Watch)"),
                ("Ready", "#00CC00", "Tight <5% from pivot (Prepare)"),
                ("Breakout", "#00F2FE", "Breaking pivot on vol (Enter)")
            ]
            
            for i, (stage, color, desc) in enumerate(stages):
                with vcp_cols[i]:
                    st.markdown(
                        f'<div style="background-color: {color}; color: {"black" if stage in ["Contracting", "Breakout"] else "white"}; padding: 10px; text-align: center; border-radius: 5px; font-weight: bold;">{stage}<br><span style="font-size: 0.8em; font-weight: normal;">{desc}</span></div>',
                        unsafe_allow_html=True
                    )

# TAB 2: Automation Controls
with tab2:
    st.header("🤖 Automated Scanner Control")
    
    running, pid = is_scanner_running()
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        if running:
            st.markdown(f'<p class="status-running">● Scanner is RUNNING (PID: {pid})</p>', unsafe_allow_html=True)
            st.info("The automated scanner is running in the background and will scan stocks every 15 minutes.")
            
            if st.button("⏹️ Stop Automated Scanner", type="secondary"):
                try:
                    proc = psutil.Process(pid)
                    proc.terminate()
                    st.success("Scanner stopped successfully!")
                    st.rerun()
                except:
                    st.error("Failed to stop scanner")
        else:
            st.markdown('<p class="status-stopped">● Scanner is STOPPED</p>', unsafe_allow_html=True)
            st.warning("The automated scanner is not running. Start it to receive automatic alerts.")
            
            if st.button("▶️ Start Automated Scanner", type="primary"):
                try:
                    subprocess.Popen(['python', 'run_automated_scanner.py'], 
                                   creationflags=subprocess.CREATE_NEW_CONSOLE if os.name == 'nt' else 0)
                    st.success("Scanner started successfully! Check the new console window.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed to start scanner: {e}")
    
    with col2:
        config = load_config()
        if config:
            st.metric("Scan Interval", f"{config.get('scanner', {}).get('interval_minutes', 15)} min")
            st.metric("Min Alert Score", config.get('alerts', {}).get('min_score', 9))
    
    # Recent Scan History
    st.subheader("📊 Recent Scan History")
    scan_history = get_scan_history()
    if not scan_history.empty:
        st.dataframe(scan_history, use_container_width=True, hide_index=True)
    else:
        st.info("No scan history yet. Start the automated scanner to see activity.")

# TAB 3: Alert History
with tab3:
    st.header("📊 Alert History")
    
    alert_history = get_alert_history()
    
    if not alert_history.empty:
        st.success(f"Total Alerts: {len(alert_history)}")
        
        for _, alert in alert_history.iterrows():
            with st.container():
                col1, col2, col3, col4 = st.columns([2, 1, 2, 2])
                with col1:
                    st.markdown(f"**{alert['ticker']}**")
                with col2:
                    st.markdown(f"Score: **{alert['score']}**/10")
                with col3:
                    st.markdown(f"VCP: {alert['vcp_stage']}")
                with col4:
                    st.markdown(f"🕐 {alert['timestamp']}")
                st.divider()
    else:
        st.info("No alerts yet. The automated scanner will log alerts here when stocks meet your criteria.")

# TAB 4: Settings
with tab4:
    st.header("⚙️ Configuration Settings")
    
    config = load_config()
    
    if config:
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Scanner Settings")
            interval = st.number_input("Scan Interval (minutes)", 
                                      min_value=5, max_value=60, 
                                      value=config.get('scanner', {}).get('interval_minutes', 15))
            
            market_hours = st.checkbox("Only scan during market hours", 
                                      value=config.get('scanner', {}).get('market_hours_only', True))
            
            max_workers = st.number_input("Max Workers", 
                                         min_value=1, max_value=20, 
                                         value=config.get('scanner', {}).get('max_workers', 10))
        
        with col2:
            st.subheader("Alert Settings")
            min_score = st.slider("Minimum Alert Score", 
                                 min_value=0, max_value=10, 
                                 value=config.get('alerts', {}).get('min_score', 9))
            
            cooldown = st.number_input("Alert Cooldown (hours)", 
                                      min_value=1, max_value=72, 
                                      value=config.get('alerts', {}).get('alert_cooldown_hours', 24))
        
        if st.button("💾 Save Configuration", type="primary"):
            config['scanner']['interval_minutes'] = interval
            config['scanner']['market_hours_only'] = market_hours
            config['scanner']['max_workers'] = max_workers
            config['alerts']['min_score'] = min_score
            config['alerts']['alert_cooldown_hours'] = cooldown
            
            save_config(config)
            st.success("✅ Configuration saved! Restart the automated scanner for changes to take effect.")
    else:
        st.error("Could not load configuration file")

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: gray;'>
    <small>Minervini Trend Template Scanner | Data from Yahoo Finance | Educational purposes only</small>
</div>
""", unsafe_allow_html=True)
