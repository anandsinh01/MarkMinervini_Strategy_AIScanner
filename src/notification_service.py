import smtplib
import yaml
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from plyer import notification
import requests
import threading
import os
from datetime import datetime

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("logs/scanner_activity.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("NotificationService")

class NotificationService:
    def __init__(self, config_path="config.yaml"):
        self.config = self._load_config(config_path)
        self.email_config = self.config.get('notifications', {}).get('email', {})
        self.desktop_config = self.config.get('notifications', {}).get('desktop', {})
        self.telegram_config = self.config.get('notifications', {}).get('telegram', {})

    def _load_config(self, config_path):
        """Load configuration from YAML file"""
        try:
            if os.path.exists(config_path):
                with open(config_path, 'r') as f:
                    return yaml.safe_load(f)
            return {}
        except Exception as e:
            logger.error(f"Error loading config: {e}")
            return {}

    def send_alert(self, stock_data):
        """Send alerts via all enabled channels"""
        ticker = stock_data.get('ticker')
        score = stock_data.get('score')
        
        logger.info(f"Triggering alert for {ticker} (Score: {score})")
        
        if self.email_config.get('enabled', False):
            threading.Thread(target=self._send_email, args=(stock_data,)).start()
            
        if self.desktop_config.get('enabled', False):
            threading.Thread(target=self._send_desktop, args=(stock_data,)).start()
            
        if self.telegram_config.get('enabled', False):
            threading.Thread(target=self._send_telegram, args=(stock_data,)).start()

    def _format_message(self, data, format_type='text'):
        """Format alert message for different channels"""
        ticker = data.get('ticker')
        score = data.get('score')
        price = data.get('price')
        vcp_stage = data.get('vcp_stage', 'N/A')
        rp = data.get('rp', 'N/A')
        
        if format_type == 'html':
            return f"""
            <html>
            <body>
                <h2>🚀 Minervini Alert: {ticker}</h2>
                <p><strong>Score: {score}/10</strong> | Price: ${price:.2f}</p>
                <ul>
                    <li><strong>VCP Stage:</strong> {vcp_stage}</li>
                    <li><strong>RS Rating:</strong> {rp}</li>
                    <li><strong>52W High:</strong> within {abs(data.get('pct_from_high', 0)):.1f}%</li>
                    <li><strong>Volatility:</strong> {'Contracting' if data.get('volatility_contracting') else 'Normal'}</li>
                </ul>
                <p><em>Generated at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</em></p>
            </body>
            </html>
            """
        else:
            return (
                f"🚀 Minervini Alert: {ticker}\n"
                f"Score: {score}/10 | Price: ${price:.2f}\n"
                f"VCP: {vcp_stage} | RS: {rp}\n"
                f"Time: {datetime.now().strftime('%H:%M:%S')}"
            )

    def _send_email(self, data):
        """Send email alert"""
        try:
            msg = MIMEMultipart()
            msg['From'] = self.email_config.get('from_email')
            msg['To'] = ", ".join(self.email_config.get('to_emails', []))
            msg['Subject'] = f"🚀 Minervini Alert: {data['ticker']} (Score: {data['score']})"
            
            body = self._format_message(data, 'html')
            msg.attach(MIMEText(body, 'html'))
            
            server = smtplib.SMTP(self.email_config.get('smtp_server'), self.email_config.get('smtp_port'))
            server.starttls()
            server.login(
                self.email_config.get('from_email'), 
                self.email_config.get('email_password')
            )
            text = msg.as_string()
            server.sendmail(
                self.email_config.get('from_email'), 
                self.email_config.get('to_emails', []), 
                text
            )
            server.quit()
            logger.info(f"Email sent for {data['ticker']}")
        except Exception as e:
            logger.error(f"Failed to send email: {e}")

    def _send_desktop(self, data):
        """Send desktop notification"""
        try:
            # Write to alert file (most reliable method)
            with open('logs/ALERTS.txt', 'a', encoding='utf-8') as f:
                f.write(f"\n{'='*60}\n")
                f.write(f"ALERT - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"{'='*60}\n")
                f.write(f"Ticker: {data['ticker']}\n")
                f.write(f"Score: {data['score']}/10\n")
                f.write(f"Price: ${data['price']:.2f}\n")
                f.write(f"VCP Stage: {data.get('vcp_stage', 'N/A')}\n")
                f.write(f"RS Rating: {data.get('rp', 'N/A')}\n")
                f.write(f"% from High: {data.get('pct_from_high', 0):.1f}%\n")
                f.write(f"{'='*60}\n")
            
            logger.info(f"Alert written to ALERTS.txt for {data['ticker']}")
            
            # Try Windows notification (best effort, don't fail if it doesn't work)
            try:
                from plyer import notification
                notification.notify(
                    title=f"Minervini: {data['ticker']}",
                    message=f"Score: {data['score']}/10 | Price: ${data['price']:.2f}",
                    timeout=10
                )
            except:
                pass  # Silently fail if notifications don't work
                
        except Exception as e:
            logger.error(f"Failed to send desktop notification: {e}")

    def _send_telegram(self, data):
        """Send Telegram message"""
        try:
            bot_token = self.telegram_config.get('bot_token')
            chat_id = self.telegram_config.get('chat_id')
            
            if not bot_token or not chat_id:
                logger.warning("Telegram credentials missing")
                return

            message = self._format_message(data, 'text')
            url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
            payload = {
                "chat_id": chat_id,
                "text": message,
                "parse_mode": "Markdown"
            }
            response = requests.post(url, json=payload)
            if response.status_code != 200:
                logger.error(f"Telegram API error: {response.text}")
            else:
                logger.info(f"Telegram sent for {data['ticker']}")
        except Exception as e:
            logger.error(f"Failed to send Telegram message: {e}")

if __name__ == "__main__":
    # Test the service
    logging.info("Testing Notification Service...")
    service = NotificationService()
    
    test_data = {
        'ticker': 'TEST',
        'score': 10,
        'price': 150.25,
        'vcp_stage': 'Ready',
        'rp': 95,
        'pct_from_high': -2.5,
        'volatility_contracting': True
    }
    
    service.send_alert(test_data)
