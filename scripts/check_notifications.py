import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

import sqlite3
import yaml

# Check database
conn = sqlite3.connect('data/scan_history.db')
c = conn.cursor()

print("="*60)
print("NOTIFICATION DIAGNOSTIC")
print("="*60)

# Get alert count
total_alerts = c.execute('SELECT COUNT(*) FROM alert_history').fetchone()[0]
print(f"\n✅ Total alerts in database: {total_alerts}")

# Get recent alerts
print("\n📊 Recent Alerts (Last 10):")
print("-"*60)
alerts = c.execute('SELECT ticker, score, vcp_stage, timestamp FROM alert_history ORDER BY id DESC LIMIT 10').fetchall()

for alert in alerts:
    ticker = alert[0]
    score = alert[1]
    vcp = alert[2]
    timestamp = alert[3]
    
    # Handle score (might be stored as bytes or int)
    if isinstance(score, bytes):
        try:
            score_val = int.from_bytes(score, byteorder='little')
        except:
            score_val = "ERROR"
    else:
        score_val = score
    
    print(f"{timestamp} | {ticker:6s} | Score: {score_val:2} | VCP: {vcp}")

conn.close()

# Check config
print("\n⚙️ Configuration:")
print("-"*60)
with open('config.yaml', 'r') as f:
    config = yaml.safe_load(f)

print(f"Min Score Required: {config['alerts']['min_score']}")
print(f"VCP Stages Required: {config['alerts']['vcp_stages']}")
print(f"Desktop Notifications: {'✅ ENABLED' if config['notifications']['desktop']['enabled'] else '❌ DISABLED'}")
print(f"Email Notifications: {'✅ ENABLED' if config['notifications']['email']['enabled'] else '❌ DISABLED'}")
print(f"Telegram Notifications: {'✅ ENABLED' if config['notifications']['telegram']['enabled'] else '❌ DISABLED'}")

print("\n💡 Why no notifications?")
print("-"*60)
print("Notifications are sent when:")
print("  1. Score >= 9 (your setting)")
print("  2. VCP Stage is 'Ready' or 'Breakout' (your setting)")
print("  3. Stock hasn't been alerted in last 24 hours")
print("\nIf VCP stage is '-', no notification is sent even with high score.")
print("\n" + "="*60)
