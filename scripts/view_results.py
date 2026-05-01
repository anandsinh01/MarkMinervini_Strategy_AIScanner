import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

"""
View Scanner Results
Shows recent scans and alerts from the database
"""
import sqlite3
from datetime import datetime

def view_results():
    conn = sqlite3.connect('data/scan_history.db')
    c = conn.cursor()
    
    print("="*60)
    print("📊 SCANNER RESULTS")
    print("="*60)
    
    # Recent Scans
    print("\n🔍 Recent Scans:")
    print("-" * 60)
    scans = c.execute('''
        SELECT timestamp, stocks_scanned, matches_found 
        FROM scan_history 
        ORDER BY id DESC 
        LIMIT 5
    ''').fetchall()
    
    if scans:
        for scan in scans:
            print(f"  {scan[0]} | Scanned: {scan[1]} | Found: {scan[2]}")
    else:
        print("  No scans yet")
    
    # Recent Alerts
    print("\n🚨 Recent Alerts:")
    print("-" * 60)
    alerts = c.execute('''
        SELECT ticker, score, vcp_stage, timestamp 
        FROM alert_history 
        ORDER BY id DESC 
        LIMIT 10
    ''').fetchall()
    
    if alerts:
        for alert in alerts:
            # Handle potential binary data in score
            try:
                score = int(alert[1]) if isinstance(alert[1], int) else alert[1]
            except:
                score = "N/A"
            print(f"  {alert[3]} | {alert[0]:6s} | Score: {score} | VCP: {alert[2]}")
    else:
        print("  No alerts yet")
    
    print("\n" + "="*60)
    conn.close()

if __name__ == "__main__":
    view_results()
