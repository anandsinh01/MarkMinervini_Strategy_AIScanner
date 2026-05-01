import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from automated_scanner import AutomatedScanner
import logging
import sys
import time

# Configure logging to stdout
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("logs/scanner_service.log")
    ]
)
logger = logging.getLogger("Main")

def main():
    logger.info("Starting Automated Minervini Scanner Service...")
    
    try:
        scanner = AutomatedScanner()
        
        # Override config for testing if needed
        # scanner.config['scanner']['market_hours_only'] = False 
        
        logger.info("Scanner initialized successfully.")
        logger.info("Press Ctrl+C to stop the service.")
        
        scanner.start()
        
    except KeyboardInterrupt:
        logger.info("Service stopping...")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
