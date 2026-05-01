"""
Minervini Trend Template Stock Scanner
A Streamlit application to scan stocks based on Mark Minervini's Trend Template criteria
"""

import streamlit as st
import pandas as pd
import yfinance as yf
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from scanner_core import evaluate_minervini_criteria, COLOR_PALETTE

# Page configuration
st.set_page_config(
    page_title="Minervini Trend Template Scanner",
    page_icon="📈",
    layout="wide"
)

# Functions imported from scanner_core to ensure consistency
# (evaluate_minervini_criteria manages the logic now)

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
    """Display scan results in a formatted table"""
    if not results:
        st.warning("No results to display")
        return
    
    # Convert to DataFrame
    df = pd.DataFrame(results)
    
    # Sort by score descending
    df = df.sort_values('score', ascending=False)
    
    # Create display DataFrame
    display_df = pd.DataFrame({
        'Ticker': df['ticker'],
        'Score': df['score'],
        'Price': df['price'].apply(lambda x: f"${x:.2f}"),
        'RP': df['rp'].apply(lambda x: f"{x:.1f}" if x else "N/A"),
        '% from High': df['pct_from_high'].apply(lambda x: f"{x:+.1f}%"),
        '% from Low': df['pct_from_low'].apply(lambda x: f"{x:+.1f}%"),
        'RS≥70': df['c1_rp_above_70'].apply(lambda x: '✓' if x else '✗'),
        'P>50MA': df['c2_price_above_sma50'].apply(lambda x: '✓' if x else '✗'),
        'P>150MA': df['c3_price_above_sma150'].apply(lambda x: '✓' if x else '✗'),
        'P>200MA': df['c4_price_above_sma200'].apply(lambda x: '✓' if x else '✗'),
        '50>150MA': df['c5_sma50_above_sma150'].apply(lambda x: '✓' if x else '✗'),
        '50>200MA': df['c6_sma50_above_sma200'].apply(lambda x: '✓' if x else '✗'),
        '150>200MA': df['c7_sma150_above_sma200'].apply(lambda x: '✓' if x else '✗'),
        '+30% Low': df['c8_price_30pct_above_low'].apply(lambda x: '✓' if x else '✗'),
        '25% High': df['c9_price_within_25pct_high'].apply(lambda x: '✓' if x else '✗'),
        '200MA↑': df['c10_sma200_trending_1month'].apply(lambda x: '✓' if x else '✗'),
        'VCP Stage': df['vcp_stage'],
        'VCP Count': df['contraction_count'].apply(lambda x: f"{x}C" if x > 0 else "-"),
        'Tightness': df['tightness_score'],
        'Pivot Dist': df['distance_from_pivot'].apply(lambda x: f"{x:+.1f}%"),
    })
    
    # Apply color coding based on score
    def color_score(val):
        score = int(val)
        color_index = min(score, len(COLOR_PALETTE) - 1)
        color = COLOR_PALETTE[color_index]
        return f'background-color: {color}; color: white; font-weight: bold'
        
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
    
    styled_df = display_df.style.applymap(color_score, subset=['Score']).applymap(color_vcp, subset=['VCP Stage'])
    
    st.dataframe(styled_df, use_container_width=True, height=600, hide_index=True)
    
    # Summary statistics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Scanned", len(df))
    with col2:
        perfect_score = len(df[df['score'] == 10])
        st.metric("Perfect 10/10", perfect_score)
    with col3:
        high_score = len(df[df['score'] >= 8])
        st.metric("Score ≥ 8", high_score)
    with col4:
        avg_score = df['score'].mean()
        st.metric("Average Score", f"{avg_score:.1f}")

# Main UI
st.title("📈 Minervini Trend Template Stock Scanner")
st.markdown("""
Scan stocks based on Mark Minervini's Trend Template criteria. Each stock is evaluated against 10 specific technical conditions.
""")

st.info("✨ **Improved Relative Performance (RP)**: Now using proper percentile ranking against top 100 S&P 500 stocks for accurate RS ratings, similar to IBD methodology.")


# Sidebar for inputs
with st.sidebar:
    st.header("Scanner Settings")
    
    # Stock list input
    st.subheader("Stock Universe")
    
    list_type = st.radio(
        "Select stock list:",
        ["Custom List", "S&P 500", "NASDAQ 100", "Dow Jones", "Russell 2000"]
    )
    
    if list_type == "Custom List":
        ticker_input = st.text_area(
            "Enter tickers (comma-separated):",
            "AAPL, MSFT, GOOGL, NVDA, TSLA, META, AMZN, NFLX, AMD, AVGO",
            height=100
        )
        tickers = [t.strip().upper() for t in ticker_input.split(',') if t.strip()]
    else:
        # Predefined lists (simplified - in production, fetch from reliable source)
        predefined_lists = {
            "S&P 500": [
                "MMM", "AOS", "ABT", "ABBV", "ACN", "ADBE", "AMD", "AES", "AFL", "A", "APD", "ABNB", "AKAM", "ALB", "ARE", "ALGN", "ALLE", "LNT", "ALL", "GOOGL", "GOOG", "MO", "AMZN", "AMCR", "AEE", "AEP", "AXP", "AIG", "AMT", "AWK", "AMP", "AME", "AMGN", "APH", "ADI", "AON", "APA", "APO", "AAPL", "AMAT", "APTV", "ACGL", "ADM", "ANET", "AJG", "AIZ", "T", "ATO", "ADSK", "ADP", "AZO", "AVB", "AVY", "AXON", "BKR", "BALL", "BAC", "BAX", "BDX", "BRK-B", "BBY", "TECH", "BIIB", "BLK", "BX", "SQ", "BK", "BA", "BKNG", "BSX", "BMY", "AVGO", "BR", "BRO", "BF-B", "BLDR", "BG", "BXP", "CHRW", "CDNS", "CZR", "CPT", "CPB", "COF", "CAH", "KMX", "CCL", "CARR", "CAT", "CBOE", "CBRE", "CDW", "COR", "CNC", "CNP", "CF", "CRL", "SCHW", "CHTR", "CVX", "CMG", "CB", "CHD", "CI", "CINF", "CTAS", "CSCO", "C", "CFG", "CLX", "CME", "CMS", "KO", "CTSH", "COIN", "CL", "CMCSA", "CAG", "COP", "ED", "STZ", "CEG", "COO", "CPRT", "GLW", "CPAY", "CTVA", "CSGP", "COST", "CTRA", "CRWD", "CCI", "CSX", "CMI", "CVS", "DHR", "DRI", "DDOG", "DVA", "DAY", "DECK", "DE", "DELL", "DAL", "DVN", "DXCM", "FANG", "DLR", "DG", "DLTR", "D", "DPZ", "DASH", "DOV", "DOW", "DHI", "DTE", "DUK", "DD", "EMN", "ETN", "EBAY", "ECL", "EIX", "EW", "EA", "ELV", "EMR", "ENPH", "ETR", "EOG", "EPAM", "EQT", "EFX", "EQIX", "EQR", "ERIE", "ESS", "EL", "EG", "EVRG", "ES", "EXC", "EXE", "EXPE", "EXPD", "EXR", "XOM", "FFIV", "FDS", "FICO", "FAST", "FRT", "FDX", "FIS", "FITB", "FSLR", "FE", "FI", "F", "FTNT", "FTV", "FOXA", "FOX", "BEN", "FCX", "GRMN", "IT", "GE", "GEHC", "GEV", "GEN", "GNRC", "GD", "GIS", "GM", "GPC", "GILD", "GPN", "GL", "GDDY", "GS", "HAL", "HIG", "HAS", "HCA", "DOC", "HSIC", "HSY", "HPE", "HLT", "HOLX", "HD", "HON", "HRL", "HST", "HWM", "HPQ", "HUBB", "HUM", "HBAN", "HII", "IBM", "IEX", "IDXX", "ITW", "INCY", "IR", "PODD", "INTC", "ICE", "IFF", "IP", "IPG", "INTU", "ISRG", "IVZ", "INVH", "IQV", "IRM", "JBHT", "JBL", "JKHY", "J", "JNJ", "JCI", "JPM", "K", "KVUE", "KDP", "KEY", "KEYS", "KMB", "KIM", "KMI", "KKR", "KLAC", "KHC", "KR", "LHX", "LH", "LRCX", "LW", "LVS", "LDOS", "LEN", "LII", "LLY", "LIN", "LYV", "LKQ", "LMT", "L", "LOW", "LULU", "LYB", "MTB", "MPC", "MKTX", "MAR", "MMC", "MLM", "MAS", "MA", "MTCH", "MKC", "MCD", "MCK", "MDT", "MRK", "META", "MET", "MTD", "MGM", "MCHP", "MU", "MSFT", "MAA", "MRNA", "MHK", "MOH", "TAP", "MDLZ", "MPWR", "MNST", "MCO", "MS", "MOS", "MSI", "MSCI", "NDAQ", "NTAP", "NFLX", "NEM", "NWSA", "NWS", "NEE", "NKE", "NI", "NDSN", "NSC", "NTRS", "NOC", "NCLH", "NRG", "NUE", "NVDA", "NVR", "NXPI", "ORLY", "OXY", "ODFL", "OMC", "ON", "OKE", "ORCL", "OTIS", "PCAR", "PKG", "PLTR", "PANW", "PARA", "PH", "PAYX", "PAYC", "PYPL", "PNR", "PEP", "PFE", "PCG", "PM", "PSX", "PNW", "PNC", "POOL", "PPG", "PPL", "PFG", "PG", "PGR", "PLD", "PRU", "PEG", "PTC", "PSA", "PHM", "PWR", "QCOM", "DGX", "RL", "RJF", "RTX", "O", "REG", "REGN", "RF", "RSG", "RMD", "RVTY", "ROK", "ROL", "ROP", "ROST", "RCL", "SPGI", "CRM", "SBAC", "SLB", "STX", "SRE", "NOW", "SHW", "SPG", "SWKS", "SJM", "SW", "SNA", "SOLV", "SO", "LUV", "SWK", "SBUX", "STT", "STLD", "STE", "SYK", "SMCI", "SYF", "SNPS", "SYY", "TMUS", "TROW", "TTWO", "TPR", "TRGP", "TGT", "TEL", "TDY", "TER", "TSLA", "TXN", "TPL", "TXT", "TMO", "TJX", "TKO", "TTD", "TSCO", "TT", "TDG", "TRV", "TRMB", "TFC", "TYL", "TSN", "USB", "UBER", "UDR", "ULTA", "UNP", "UAL", "UPS", "URI", "UNH", "UHS", "VLO", "VTR", "VLTO", "VRSN", "VRSK", "VZ", "VRTX", "VTRS", "VICI", "V", "VST", "VMC", "WRB", "GWW", "WAB", "WBA", "WMT", "DIS", "WBD", "WM", "WAT", "WEC", "WFC", "WELL", "WST", "WDC", "WY", "WSM", "WMB", "WTW", "WDAY", "WYNN", "XEL", "XYL", "YUM", "ZBRA", "ZBH", "ZTS"
            ],
            "NASDAQ 100": [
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
            ],
            "Dow Jones": [
                "AAPL", "MSFT", "UNH", "GS", "HD", "MCD", "V", "BA", "CAT", "AMGN",
                "JNJ", "JPM", "CVX", "CRM", "KO", "HON", "MRK", "DIS", "TRV", "PG",
                "AXP", "IBM", "NKE", "WMT", "MMM", "DOW", "CSCO", "INTC", "VZ", "WBA"
            ],
            "Russell 2000": [
                "BE", "CRDO", "KTOS", "FN", "HL", "SATS", "CDE", "NXT", "IONQ", "GH", "RMBS", "BBIO", "AVAV", "STRL", "DY", "SPXC", "APLD", "AEIS", "TTMI", "ENSG", "GTLS", "MDGL", "OKLO", "UMBF", "UEC", "ARWR", "LUMN", "IDCC", "CMC", "ONB", "COMP", "RNA", "QBTS", "PRIM", "WTS", "CTRE", "MOGA", "JBTM", "AHR", "ORA", "PRAX", "SITM", "MOD", "AXSM", "JXN", "SANM", "CYTK", "FLR", "RGTI", "HQY", "ZWS", "EAT", "CADE", "SMTC", "KRYS", "FSS", "IBP", "CWAN", "ENS", "FCFS", "PL", "GKOS", "CWST", "GATX", "JOBY", "TRNO", "GBCI", "PIPR", "PCVX", "RIOT", "HIMS", "MIR", "CIFR", "VLY", "TXNM", "UFPI", "EPRT", "TMHC", "HUT", "ESNT", "PTCT", "UBSI", "RHP", "HWC", "ESE", "CORZ", "FORM", "POR", "SSRM", "OPCH", "AUB", "BIPC", "RYTM", "ACA", "VSAT", "BOOT", "UUUU", "HOMB", "SWX", "MMS", "BKH", "ALKS", "BCPC", "ABCB", "COGT", "SNEX", "NUVL", "LMND", "BCO", "MRCY", "GVA", "ROAD", "LEU", "STEP", "CRNX", "CSW", "HRI", "KRG", "AX", "ACHR", "NPO", "NOVT", "MATX", "IRTC", "SR", "RDNT", "NJR", "SIGI", "CNR", "CVCO", "AROC", "GPI", "BMI", "SKY", "AGX", "QLYS", "VSEC", "MTH", "MMSI", "PTGX", "HCC", "CNX", "OGS", "CRSP", "ATMU", "ABG", "PLXS", "ACIW", "WULF", "TMDX", "RUN", "EOSE", "BDC", "RIG", "SLAB", "VIAV", "ANF", "MAC", "LNTH", "ASB", "PECO", "EBC", "ITRI", "RDN", "TCBI", "OSIS", "MGY", "TGTX", "NE", "SBRA", "BTU", "MC", "LTH", "LAUR", "PFSI", "REZI", "PI", "BTSG", "IESC", "FTDR", "TDS", "MUR", "URBN", "FFIN", "FOLD", "PATK", "POWL", "INDV", "HASI", "STNE", "MWA", "NWE", "SFBS", "UCB", "DOCN", "ATGE", "PJT", "AIR", "KYMR", "WK", "IRT", "QTWO", "MIRM", "CNO", "INDB", "SXT", "CVLT", "SKYW", "FLG", "VISN", "VRNS", "KNF", "MARA", "GLNG", "TEX", "MYRG", "VSCO", "WHD", "UPST", "ADMA", "FELE", "GRAL", "IBOC", "CBT", "RUSHA", "ENVA", "LGND", "ZETA", "CELC", "VICR", "KAI", "EXPO", "AEO", "PRM", "BOX", "SOUN", "FULT", "NHI", "GHC", "CRC", "OUT", "CALM", "CLSK", "SKT", "RNST", "VAL", "KBH", "PSMT", "SIG", "AZZ", "ICUI", "SRRK", "ASO", "BKU", "WSFS", "KFY", "NG", "ALHC", "PII", "DAN", "FBP", "TPC", "LBRT", "LCII", "SPSC", "BNL", "LIVN", "CDP", "KGS", "DORM", "SHAK", "FIBK", "AVNT", "WSBC", "OTTR", "CALX", "CATY", "MZTI", "MHO", "AVA", "PCH", "SYNA", "REVG", "GNW", "CBU", "HAE", "ACAD", "KTB", "SLG", "BGC", "HP", "FUL", "GSAT", "VRRM", "PLMR", "XENE", "OPLN", "SHOO", "GFF", "PBH", "TDW", "CSTM", "BXMT", "WAY", "VCYT", "BCC", "VCTR", "GPOR", "LRN", "OII", "CGON", "UNF", "TGNA", "NMIH", "HNI", "BOH", "TERN", "BKD", "HWKN", "TBBK", "PPTA", "KLIC", "RRR", "YOU", "AAP", "ITGR", "SBCF", "WDFC", "CPK", "OSCR", "BEAM", "SXI", "LXP", "GTX", "SFNC", "ARQT", "HURN", "MGEE", "ADPT", "HUBG", "FFBC", "XMTR", "ACLS", "CARG", "DNLI", "CPRI", "TPH", "APAM", "ABM", "AWR", "APGE", "IDYA", "MTRN", "PBF", "CPRX", "MGRC", "BL", "TENB", "DNOW", "APLE", "DBRG", "LQDA", "ACMR", "PLUG", "HGV", "STNG", "AMBA", "TOWN", "SPHR", "WRBY", "HE", "DIOD", "BBAI", "VRDN", "NATL", "TARS", "SUPN", "CAKE", "PRVA", "CWT", "PHIN", "GT", "KMT", "AKR", "COCO", "UPWK", "GOLF", "BANC", "VERA", "CVBF", "PTEN", "AMR", "WAFD", "VC", "NMRK", "POWI", "CUBI", "TWST", "PFS", "CENX", "CON", "JOE", "UE", "FCPT", "TVTX", "NSIT", "BBT", "SDRL", "SMR", "NGVT", "TRMK", "ATRO", "MSGE", "PRK", "IMNM", "CNK", "FBK", "LC", "TXG", "ATKR", "RXO", "CC", "AGYS", "UNFI", "RELY", "ACLX", "OI", "ALRM", "FRSH", "CHEF", "MCY", "PTON", "CURB", "NOG", "FBNC", "IVT", "INSW", "USAR", "OMCL", "SYRE", "BANF", "QUBT", "SEI", "PLUS", "FRME", "NBTB", "AAOI", "TRN", "CSGS", "CWK", "HI", "BELFB", "VSH", "DYN", "NEOG", "CTRI", "SM", "LUNR", "GEO", "BANR", "CRGY", "HLIO", "NTB", "ASGN", "MRX", "BUSE", "PAGS", "PRDO", "DX", "GRBK", "EFSC", "MGNI", "TPB", "AMRX", "MTX", "INTA", "EPAC", "TIC", "CECO", "WD", "BLKB", "BULL", "LASR", "BRZE", "ARR", "GENI", "CASH", "KWR", "EYE", "IE", "KN", "IRON", "UCTT", "WT", "PLAB", "OCUL", "ADEA", "SLNO", "ARCB", "ANDE", "NTCT", "BUR", "CRVL", "KALU", "ALG", "EWTX", "CALY", "CXW", "WERN", "LION", "STRA", "EXTR", "DRH", "CBZ", "NRIX", "KSS", "OSW", "IOSP", "ADUS", "AVDL", "VECO", "NIC", "NWN", "WLDN", "EVTC", "GNL", "IMVT", "ARDX", "STC", "HMN", "UFPT", "HLMN", "FCF", "ATRC", "GEF", "NWBI", "DAVE", "QDEL", "LGN", "WGS", "VCEL", "FLNC", "ERAS", "PAYO", "TNET", "CNS", "DHT", "ADNT", "PGNY", "SNDX", "TILE", "SMPL", "INOD", "AVPT", "RCUS", "ATEC", "NHC", "SONO", "SYBT", "MD", "PRGS", "IPAR", "ROG", "BATRK", "BHE", "LMAT", "PARR", "RXRX", "OFG", "AORT", "IBRX", "KNTK", "HLF", "AUPH", "SLVM", "BFH", "ARRY", "DBD", "BWIN", "HTO", "ICFI", "CLDX", "DK", "MNKD", "WOR", "FUN", "AIN", "CRK", "CHCO", "DXPE", "YELP", "CCS", "PRCT", "AZTA", "HRMY", "HCI", "SHO"
            ]
        }
        tickers = predefined_lists.get(list_type, [])
        st.info(f"Using {len(tickers)} stocks from {list_type} (sample)")
    
    # Filter options
    st.subheader("Filters")
    min_score = st.slider("Minimum Score", 0, 10, 0)
    
    st.subheader("VCP Filters")
    show_only_ready = st.checkbox("Show only VCP Ready/Breakout")
    max_pivot_dist = st.slider("Max Distance from Pivot (%)", 0, 20, 10)
    
    # Scan button
    scan_button = st.button("🔍 Scan Stocks", type="primary", use_container_width=True)

# Main content area
if scan_button:
    if not tickers:
        st.error("Please enter at least one ticker symbol")
    else:
        st.info(f"Scanning {len(tickers)} stocks...")
        
        # Perform scan
        results = scan_stocks(tickers, max_workers=5)
        
        if results:
            # Filter by minimum score
            filtered_results = [r for r in results if r['score'] >= min_score]
            
            # Apply VCP filters
            if show_only_ready:
                filtered_results = [r for r in filtered_results if r['vcp_stage'] in ['Ready', 'Breakout']]
            
            if max_pivot_dist < 20:
                filtered_results = [r for r in filtered_results if abs(r['distance_from_pivot']) <= max_pivot_dist]
            
            if filtered_results:
                st.success(f"Found {len(filtered_results)} stocks matching criteria (Score ≥ {min_score})")
                display_results(filtered_results)
                
                # Export option
                st.subheader("Export Results")
                df_export = pd.DataFrame(filtered_results)
                csv = df_export.to_csv(index=False)
                st.download_button(
                    label="📥 Download CSV",
                    data=csv,
                    file_name=f"minervini_scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
            else:
                st.warning(f"No stocks found with score ≥ {min_score}")
        else:
            st.error("No valid results obtained from scan")
else:
    # Display instructions when no scan is running
    st.info("👈 Configure your settings in the sidebar and click 'Scan Stocks' to begin")
    
    # Show criteria legend
    st.subheader("Minervini Trend Template Criteria")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        **The 10 Criteria:**
        1. **RS≥70** - Relative Strength ≥ 70
        2. **P>50MA** - Price > SMA 50
        3. **P>150MA** - Price > SMA 150
        4. **P>200MA** - Price > SMA 200
        5. **50>150MA** - SMA 50 > SMA 150
        """)
    
    with col2:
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
    cols = st.columns(11)
    for i, color in enumerate(COLOR_PALETTE):
        with cols[i]:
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

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: gray;'>
    <small>Data provided by Yahoo Finance | This tool is for educational purposes only | Not financial advice</small>
</div>
""", unsafe_allow_html=True)
