import time
import schedule
import yaml
import logging
import sqlite3
import pandas as pd
from datetime import datetime, time as dtime
import pytz
from concurrent.futures import ThreadPoolExecutor, as_completed
from notification_service import NotificationService
from scanner_core import evaluate_minervini_criteria

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("logs/scanner_activity.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("AutomatedScanner")

class AutomatedScanner:
    def __init__(self, config_path="config.yaml"):
        self.config = self._load_config(config_path)
        self.notification_service = NotificationService(config_path)
        self.db_path = "data/scan_history.db"
        self._init_db()
        
        # Load ticker lists
        self.tickers = self._load_tickers()
        
    def _load_config(self, config_path):
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)

    def _init_db(self):
        """Initialize SQLite database for history"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # Table for scan history
        c.execute('''
            CREATE TABLE IF NOT EXISTS scan_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                stocks_scanned INTEGER,
                matches_found INTEGER
            )
        ''')
        
        # Table for alerts to prevent duplicates
        c.execute('''
            CREATE TABLE IF NOT EXISTS alert_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT,
                score INTEGER,
                vcp_stage TEXT,
                timestamp TEXT
            )
        ''')
        
        conn.commit()
        conn.close()

    def _load_tickers(self):
        """Load tickers based on config"""
        # In a real scenario, you'd fetch these dynamically
        # For now, we'll use a comprehensive list or the ones from the main app
        # This is a sample combined list - in production use a library like 'tickers' or 'yfinance' to fetch indices
        
        sp500_sample = [
            "MMM", "AOS", "ABT", "ABBV", "ACN", "ADBE", "AMD", "AES", "AFL", "A", "APD", "ABNB", "AKAM", "ALB", 
            "ARE", "ALGN", "ALLE", "LNT", "ALL", "GOOGL", "GOOG", "MO", "AMZN", "AMCR", "AEE", "AEP", "AXP", 
            "AIG", "AMT", "AWK", "AMP", "AME", "AMGN", "APH", "ADI", "AON", "APA", "APO", "AAPL", "AMAT", "APTV",
            "ACGL", "ADM", "ANET", "AJG", "AIZ", "T", "ATO", "ADSK", "ADP", "AZO", "AVB", "AVY", "AXON", "BKR", 
            "BALL", "BAC", "BAX", "BDX", "BRK-B", "BBY", "TECH", "BIIB", "BLK", "BX", "SQ", "BK", "BA", "BKNG", 
            "BSX", "BMY", "AVGO", "BR", "BRO", "BF-B", "BLDR", "BG", "BXP", "CHRW", "CDNS", "CZR", "CPT", "CPB", 
            "COF", "CAH", "KMX", "CCL", "CARR", "CAT", "CBOE", "CBRE", "CDW", "COR", "CNC", "CNP", "CF", "CRL", 
            "SCHW", "CHTR", "CVX", "CMG", "CB", "CHD", "CI", "CINF", "CTAS", "CSCO", "C", "CFG", "CLX", "CME", 
            "CMS", "KO", "CTSH", "COIN", "CL", "CMCSA", "CAG", "COP", "ED", "STZ", "CEG", "COO", "CPRT", "GLW", 
            "CPAY", "CTVA", "CSGP", "COST", "CTRA", "CRWD", "CCI", "CSX", "CMI", "CVS", "DHR", "DRI", "DDOG", 
            "DVA", "DAY", "DECK", "DE", "DELL", "DAL", "DVN", "DXCM", "FANG", "DLR", "DG", "DLTR", "D", "DPZ", 
            "DASH", "DOV", "DOW", "DHI", "DTE", "DUK", "DD", "EMN", "ETN", "EBAY", "ECL", "EIX", "EW", "EA", 
            "ELV", "EMR", "ENPH", "ETR", "EOG", "EPAM", "EQT", "EFX", "EQIX", "EQR", "ERIE", "ESS", "EL", "EG", 
            "EVRG", "ES", "EXC", "EXE", "EXPE", "EXPD", "EXR", "XOM", "FFIV", "FDS", "FICO", "FAST", "FRT", 
            "FDX", "FIS", "FITB", "FSLR", "FE", "FI", "F", "FTNT", "FTV", "FOXA", "FOX", "BEN", "FCX", "GRMN", 
            "IT", "GE", "GEHC", "GEV", "GEN", "GNRC", "GD", "GIS", "GM", "GPC", "GILD", "GPN", "GL", "GDDY", 
            "GS", "HAL", "HIG", "HAS", "HCA", "DOC", "HSIC", "HSY", "HPE", "HLT", "HOLX", "HD", "HON", "HRL", 
            "HST", "HWM", "HPQ", "HUBB", "HUM", "HBAN", "HII", "IBM", "IEX", "IDXX", "ITW", "INCY", "IR", 
            "PODD", "INTC", "ICE", "IFF", "IP", "IPG", "INTU", "ISRG", "IVZ", "INVH", "IQV", "IRM", "JBHT", 
            "JBL", "JKHY", "J", "JNJ", "JCI", "JPM", "K", "KVUE", "KDP", "KEY", "KEYS", "KMB", "KIM", "KMI", 
            "KKR", "KLAC", "KHC", "KR", "LHX", "LH", "LRCX", "LW", "LVS", "LDOS", "LEN", "LII", "LLY", "LIN", 
            "LYV", "LKQ", "LMT", "L", "LOW", "LULU", "LYB", "MTB", "MPC", "MKTX", "MAR", "MMC", "MLM", "MAS", 
            "MA", "MTCH", "MKC", "MCD", "MCK", "MDT", "MRK", "META", "MET", "MTD", "MGM", "MCHP", "MU", "MSFT", 
            "MAA", "MRNA", "MHK", "MOH", "TAP", "MDLZ", "MPWR", "MNST", "MCO", "MS", "MOS", "MSI", "MSCI", 
            "NDAQ", "NTAP", "NFLX", "NEM", "NWSA", "NWS", "NEE", "NKE", "NI", "NDSN", "NSC", "NTRS", "NOC", 
            "NCLH", "NRG", "NUE", "NVDA", "NVR", "NXPI", "ORLY", "OXY", "ODFL", "OMC", "ON", "OKE", "ORCL", 
            "OTIS", "PCAR", "PKG", "PLTR", "PANW", "PARA", "PH", "PAYX", "PAYC", "PYPL", "PNR", "PEP", "PFE", 
            "PCG", "PM", "PSX", "PNW", "PNC", "POOL", "PPG", "PPL", "PFG", "PG", "PGR", "PLD", "PRU", "PEG", 
            "PTC", "PSA", "PHM", "PWR", "QCOM", "DGX", "RL", "RJF", "RTX", "O", "REG", "REGN", "RF", "RSG", 
            "RMD", "RVTY", "ROK", "ROL", "ROP", "ROST", "RCL", "SPGI", "CRM", "SBAC", "SLB", "STX", "SRE", 
            "NOW", "SHW", "SPG", "SWKS", "SJM", "SW", "SNA", "SOLV", "SO", "LUV", "SWK", "SBUX", "STT", 
            "STLD", "STE", "SYK", "SMCI", "SYF", "SNPS", "SYY", "TMUS", "TROW", "TTWO", "TPR", "TRGP", "TGT", 
            "TEL", "TDY", "TER", "TSLA", "TXN", "TPL", "TXT", "TMO", "TJX", "TKO", "TTD", "TSCO", "TT", "TDG", 
            "TRV", "TRMB", "TFC", "TYL", "TSN", "USB", "UBER", "UDR", "ULTA", "UNP", "UAL", "UPS", "URI", 
            "UNH", "UHS", "VLO", "VTR", "VLTO", "VRSN", "VRSK", "VZ", "VRTX", "VTRS", "VICI", "V", "VST", 
            "VMC", "WRB", "GWW", "WAB", "WBA", "WMT", "DIS", "WBD", "WM", "WAT", "WEC", "WFC", "WELL", "WST", 
            "WDC", "WY", "WSM", "WMB", "WTW", "WDAY", "WYNN", "XEL", "XYL", "YUM", "ZBRA", "ZBH", "ZTS",
            "NVDA" # Redundant but ensures it's there
        ]
        return list(set(sp500_sample)) # Remove duplicates

    def is_market_open(self):
        """Check if US market is open"""
        if not self.config['scanner']['market_hours_only']:
            return True
            
        tz = pytz.timezone('US/Eastern')
        now = datetime.now(tz)
        
        # Check weekend
        if now.weekday() >= 5: # Sat or Sun
            return False
            
        # Check hours (9:30 AM to 4:00 PM)
        start_time = dtime(9, 30)
        end_time = dtime(16, 0)
        
        return start_time <= now.time() <= end_time

    def should_alert(self, ticker, score, vcp_stage):
        """Check if we should alert for this ticker (avoid duplicates)"""
        # Criteria check
        min_score = self.config['alerts']['min_score']
        target_stages = self.config['alerts']['vcp_stages']
        
        if score < min_score:
            return False
            
        # VCP check (only if stages are specified)
        if target_stages and vcp_stage not in target_stages:
            return False
        
        # Duplicate check - database
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # Check if alerted in last X hours
        cooldown = self.config['alerts']['alert_cooldown_hours']
        
        c.execute('''
            SELECT timestamp FROM alert_history 
            WHERE ticker = ? AND timestamp > datetime('now', ?)
        ''', (ticker, f'-{cooldown} hours'))
        
        result = c.fetchone()
        conn.close()
        
        # If result found, we already alerted recently
        return result is None

    def run_scan(self):
        """Execute the scan operation"""
        if not self.is_market_open():
            logger.info("Market closed. Skipping scan.")
            return

        logger.info(f"Starting scan for {len(self.tickers)} stocks...")
        
        results = []
        max_workers = self.config['scanner']['max_workers']
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_ticker = {
                executor.submit(evaluate_minervini_criteria, ticker): ticker 
                for ticker in self.tickers
            }
            
            for future in as_completed(future_to_ticker):
                ticker = future_to_ticker[future]
                try:
                    res = future.result()
                    if res:
                        results.append(res)
                        
                        # Check for alert
                        if self.should_alert(ticker, res['score'], res['vcp_stage']):
                            self._trigger_alert(res)
                            
                except Exception as e:
                    logger.error(f"Error scanning {ticker}: {e}")

        # Log scan completion
        self._log_scan(len(self.tickers), len(results))
        logger.info(f"Scan complete. Found {len(results)} valid results.")

    def _trigger_alert(self, data):
        """Handle new alert"""
        # Save to DB
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('''
            INSERT INTO alert_history (ticker, score, vcp_stage, timestamp)
            VALUES (?, ?, ?, datetime('now'))
        ''', (data['ticker'], data['score'], data['vcp_stage']))
        conn.commit()
        conn.close()
        
        # Send Notification
        self.notification_service.send_alert(data)

    def _log_scan(self, scanned_count, match_count):
        """Log scan summary to DB"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('''
            INSERT INTO scan_history (timestamp, stocks_scanned, matches_found)
            VALUES (datetime('now'), ?, ?)
        ''', (scanned_count, match_count))
        conn.commit()
        conn.close()

    def start(self):
        """Start the scheduler"""
        interval = self.config['scanner']['interval_minutes']
        logger.info(f"Scheduler started. Scanning every {interval} minutes.")
        
        # Run immediately first
        self.run_scan()
        
        # Schedule future runs
        schedule.every(interval).minutes.do(self.run_scan)
        
        while True:
            schedule.run_pending()
            time.sleep(1)

if __name__ == "__main__":
    scanner = AutomatedScanner()
    try:
        scanner.start()
    except KeyboardInterrupt:
        logger.info("Scanner stopped by user.")
