import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

"""
Real-time Alert Viewer
Monitors ALERTS.txt and displays new alerts as they come in
"""
import time
import os
from datetime import datetime

def watch_alerts():
    alert_file = "logs/ALERTS.txt"
    
    print("="*70)
    print(" "*20 + "MINERVINI SCANNER - LIVE ALERTS")
    print("="*70)
    print(f"Watching: {alert_file}")
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    print("\nPress Ctrl+C to stop\n")
    
    # Track file size to detect new content
    last_size = 0
    
    try:
        while True:
            if os.path.exists(alert_file):
                current_size = os.path.getsize(alert_file)
                
                if current_size > last_size:
                    # New content added
                    with open(alert_file, 'r', encoding='utf-8') as f:
                        f.seek(last_size)  # Go to where we left off
                        new_content = f.read()
                        if new_content.strip():
                            print(new_content, end='')
                    
                    last_size = current_size
            
            time.sleep(2)  # Check every 2 seconds
            
    except KeyboardInterrupt:
        print("\n\n" + "="*70)
        print("Alert viewer stopped.")
        print("="*70)

if __name__ == "__main__":
    watch_alerts()
