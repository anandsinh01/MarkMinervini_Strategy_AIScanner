import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

import logging
import sys
from automated_scanner import AutomatedScanner
from notification_service import NotificationService
import time

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger("Verification")

def verify_system():
    print("="*60)
    print("🧪 Verifying Automated Scanner Setup")
    print("="*60)
    
    # 1. Test Configuration
    print("\n[1/3] Checking Configuration...")
    try:
        scanner = AutomatedScanner()
        print("✅ Configuration loaded successfully")
        print(f"   - Stocks to scan: {len(scanner.tickers)}")
        print(f"   - Interval: {scanner.config['scanner']['interval_minutes']} mins")
        print(f"   - Email: {scanner.config['notifications']['email']['from_email']}")
    except Exception as e:
        print(f"❌ Configuration Error: {e}")
        return

    # 2. Test Notifications
    print("\n[2/3] Testing Notifications...")
    print("   Sending test alerts to configured channels...")
    
    test_data = {
        'ticker': 'TEST-Notification',
        'score': 10,
        'price': 123.45,
        'vcp_stage': 'Ready',
        'rp': 99,
        'volatility_contracting': True,
        'pct_from_high': -1.5
    }
    
    try:
        scanner.notification_service.send_alert(test_data)
        print("✅ Test notifications sent (Check your Email/Telegram/System Tray)")
    except Exception as e:
        print(f"❌ Notification Error: {e}")

    # 3. Test Scan Logic (Quick Scan)
    print("\n[3/3] Running Quick Diagnostic Scan...")
    print("   Scanning 3 stocks only (ignoring market hours)...")
    
    original_tickers = scanner.tickers
    scanner.tickers = ['AAPL', 'MSFT', 'NVDA'] # Fast test
    scanner.config['scanner']['market_hours_only'] = False # Force run
    
    try:
        scanner.run_scan()
        print("✅ Scan execution successful")
        print(f"   - Check 'logs/scanner_activity.log' for details")
        print(f"   - Check 'data/scan_history.db' for records")
    except Exception as e:
        print(f"❌ Scan execution failed: {e}")
    
    print("\n" + "="*60)
    print("🎉 Verification Complete!")
    print("To start the continuous scanner, run: python run_automated_scanner.py")
    print("="*60)

if __name__ == "__main__":
    verify_system()
