import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

"""
Stop the automated scanner gracefully
"""
import psutil
import sys

def stop_scanner():
    """Find and stop the automated scanner process"""
    stopped = False
    
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmdline = proc.info.get('cmdline', [])
            if cmdline and 'run_automated_scanner.py' in ' '.join(cmdline):
                print(f"Found scanner process (PID: {proc.info['pid']})")
                print("Stopping scanner...")
                proc.terminate()
                proc.wait(timeout=5)
                print("✅ Scanner stopped successfully!")
                stopped = True
                break
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.TimeoutExpired):
            continue
    
    if not stopped:
        print("ℹ️  No running scanner process found.")
        print("The scanner may have already been stopped.")
    
    return stopped

if __name__ == "__main__":
    stop_scanner()
