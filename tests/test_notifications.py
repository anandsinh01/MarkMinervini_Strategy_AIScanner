import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

"""
Test different notification methods to find what works on your system
"""
import os
import sys
from datetime import datetime

print("="*60)
print("TESTING NOTIFICATION METHODS")
print("="*60)

# Method 1: Try win10toast (Windows native)
print("\n[1/4] Testing Windows 10 Toast Notifications...")
try:
    from win10toast import ToastNotifier
    toaster = ToastNotifier()
    toaster.show_toast(
        "Minervini Scanner Alert",
        "NVDA - Score: 10/10 - Test Alert",
        duration=10,
        threaded=True
    )
    print("✅ Windows Toast notification sent!")
except ImportError:
    print("❌ win10toast not installed. Installing...")
    os.system("pip install win10toast")
    print("Please run this script again after installation.")
except Exception as e:
    print(f"❌ Failed: {e}")

# Method 2: Try plyer
print("\n[2/4] Testing Plyer Notifications...")
try:
    from plyer import notification
    notification.notify(
        title="Minervini Scanner Alert",
        message="AAPL - Score: 10/10 - Test Alert",
        timeout=10
    )
    print("✅ Plyer notification sent!")
except Exception as e:
    print(f"❌ Failed: {e}")

# Method 3: Create a visible alert file
print("\n[3/4] Creating Alert Log File...")
try:
    alert_file = "logs/ALERTS.txt"
    with open(alert_file, 'a') as f:
        f.write(f"\n{'='*60}\n")
        f.write(f"🚨 ALERT - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"{'='*60}\n")
        f.write("Ticker: MSFT\n")
        f.write("Score: 10/10\n")
        f.write("Price: $420.50\n")
        f.write("VCP Stage: Ready\n")
        f.write(f"{'='*60}\n")
    print(f"✅ Alert written to {alert_file}")
    print(f"   Open this file to see alerts in real-time!")
except Exception as e:
    print(f"❌ Failed: {e}")

# Method 4: System beep
print("\n[4/4] Testing System Beep...")
try:
    import winsound
    winsound.Beep(1000, 500)  # 1000 Hz for 500ms
    print("✅ System beep played!")
except Exception as e:
    print(f"❌ Failed: {e}")

print("\n" + "="*60)
print("RESULTS:")
print("="*60)
print("If you didn't see/hear any notifications:")
print("1. Check Windows Notification Settings")
print("2. Check ALERTS.txt file for written alerts")
print("3. Email notifications require Gmail App Password setup")
print("\nRecommendation: Use ALERTS.txt file for reliable alerts")
print("="*60)
