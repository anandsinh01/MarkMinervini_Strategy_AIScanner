import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

import smtplib
import yaml
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

def test_email():
    config_path = "config.yaml"
    if not os.path.exists(config_path):
        print(f"Error: {config_path} not found")
        return

    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    email_config = config.get('notifications', {}).get('email', {})
    
    print("--- Email Configuration Test ---")
    print(f"Enabled in config: {email_config.get('enabled')}")
    print(f"SMTP Server: {email_config.get('smtp_server')}")
    print(f"SMTP Port: {email_config.get('smtp_port')}")
    print(f"From Email: {email_config.get('from_email')}")
    print(f"To Emails: {email_config.get('to_emails')}")
    print("-" * 32)

    try:
        print("\nAttempting to connect to SMTP server...")
        msg = MIMEMultipart()
        msg['From'] = email_config.get('from_email')
        msg['To'] = ", ".join(email_config.get('to_emails', []))
        msg['Subject'] = "Minervini Scanner: SMTP Test"
        
        body = "This is a test email from your Minervini Stock Scanner setup."
        msg.attach(MIMEText(body, 'plain'))
        
        server = smtplib.SMTP(email_config.get('smtp_server'), email_config.get('smtp_port'))
        server.set_debuglevel(1)  # Show SMTP dialogue
        server.starttls()
        
        print("\nAttempting login...")
        server.login(
            email_config.get('from_email'), 
            email_config.get('email_password')
        )
        
        print("\nSending test email...")
        server.sendmail(
            email_config.get('from_email'), 
            email_config.get('to_emails', []), 
            msg.as_string()
        )
        
        server.quit()
        print("\nSUCCESS: Email sent successfully!")
        
    except smtplib.SMTPAuthenticationError:
        print("\nERROR: Authentication Failed.")
        print("POSSIBLE CAUSES:")
        print("1. If using Gmail, you MUST use an 'App Password', not your regular password.")
        print("2. 2-Step Verification must be enabled on your Google account to create an App Password.")
        print("3. Check if your email address is correct in config.yaml.")
    except Exception as e:
        print(f"\nERROR: {str(e)}")

if __name__ == "__main__":
    test_email()
