import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

"""
Quick Test Script - Run a single scan immediately
This scans just 5 stocks to show you how the system works
"""
import logging
import sys
from automated_scanner import AutomatedScanner

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("logs/scanner_activity.log")
    ]
)
logger = logging.getLogger("QuickTest")

def main():
    print("="*60)
    print("🚀 QUICK TEST - Automated Scanner")
    print("="*60)
    print("\nThis will scan 5 stocks and show you how alerts work.")
    print("Desktop notifications will appear if stocks meet criteria.\n")
    
    try:
        # Initialize scanner
        scanner = AutomatedScanner()
        
        # Override to scan just a few stocks for quick test
        scanner.tickers = ['AAPL', 'MSFT', 'NVDA', 'GOOGL', 'TSLA']
        
        print(f"📊 Scanning {len(scanner.tickers)} stocks...")
        print(f"   Alert threshold: Score ≥ {scanner.config['alerts']['min_score']}")
        print(f"   VCP Stages: {scanner.config['alerts']['vcp_stages']}\n")
        
        # Run one scan
        scanner.run_scan()
        
        print("\n" + "="*60)
        print("✅ Scan Complete!")
        print("="*60)
        print("\nCheck:")
        print("  - Desktop notifications (if any stocks qualified)")
        print("  - scanner_activity.log for details")
        print("  - scan_history.db for records")
        print("\nTo run continuous scanning: python run_automated_scanner.py")
        print("="*60)
        
    except KeyboardInterrupt:
        print("\n\nScan interrupted by user.")
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        print(f"\n❌ Error occurred: {e}")
        print("Check scanner_activity.log for details")

if __name__ == "__main__":
    main()
