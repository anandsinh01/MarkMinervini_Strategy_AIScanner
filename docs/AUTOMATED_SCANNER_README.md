# 🚀 Automated Minervini Scanner

Your Minervini Trend Template scanner now runs automatically and sends you alerts when high-quality trading setups appear!

## ✨ What It Does

- **Continuous Scanning**: Automatically scans stocks every 15 minutes during market hours
- **Smart Filtering**: Only alerts when stocks score 9-10/10 on Minervini criteria
- **VCP Detection**: Focuses on "Ready" and "Breakout" VCP stages
- **Multi-Channel Alerts**:
  - 🖥️ Desktop notifications (Windows toast)
  - 📧 Email alerts (when configured)
  - 📱 Telegram messages (when configured)
- **No Duplicates**: Won't spam you - 24-hour cooldown per stock

## 🎯 Quick Start

### 1. Test It Now (5 stocks, immediate)
```bash
python quick_test.py
```
This scans AAPL, MSFT, NVDA, GOOGL, TSLA and shows desktop notifications if they qualify.

### 2. View Results
```bash
python view_results.py
```
Shows recent scans and alerts from the database.

### 3. Run Continuous Scanner
```bash
python run_automated_scanner.py
```
Starts the automated scanner that runs every 15 minutes.

## ⚙️ Configuration

Edit `config.yaml` to customize:

### Scanner Settings
```yaml
scanner:
  interval_minutes: 15          # How often to scan
  market_hours_only: true       # Only scan 9:30 AM - 4:00 PM ET
  max_workers: 10               # Parallel threads
```

### Alert Thresholds
```yaml
alerts:
  min_score: 9                  # Minimum score (0-10)
  vcp_stages: ["Ready", "Breakout"]  # VCP stages to alert on
  max_pivot_distance: 5         # Max % from pivot point
  alert_cooldown_hours: 24      # Hours before re-alerting same stock
```

### Email Setup (Optional)
```yaml
notifications:
  email:
    enabled: true
    from_email: "your-email@gmail.com"
    email_password: "YOUR_APP_PASSWORD"  # ⚠️ Use App Password, not regular password
    to_emails: 
      - "alert-email@gmail.com"
```

**To get Gmail App Password:**
1. Go to https://myaccount.google.com/apppasswords
2. Generate a new app password
3. Copy it to `config.yaml`

### Telegram Setup (Optional)
```yaml
notifications:
  telegram:
    enabled: true
    bot_token: "YOUR_BOT_TOKEN"
    chat_id: "YOUR_CHAT_ID"
```

**To get Telegram credentials:**
1. Message @BotFather on Telegram, create a bot
2. Copy the bot token
3. Message @userinfobot to get your chat ID

## 📊 Files Created

- `scan_history.db` - SQLite database with all scans and alerts
- `scanner_activity.log` - Detailed log of all activity
- `scanner_service.log` - Service-level logs

## 🔧 Scripts

| Script | Purpose |
|--------|---------|
| `quick_test.py` | Test scan (5 stocks, immediate) |
| `run_automated_scanner.py` | Start continuous scanning |
| `view_results.py` | View scan history and alerts |
| `verify_setup.py` | Test configuration and notifications |

## 💡 Tips

1. **Start with quick_test.py** to see how it works
2. **Desktop notifications only** work when configured (enabled by default)
3. **Email requires App Password** - regular Gmail password won't work
4. **Market hours** - Set `market_hours_only: false` to test anytime
5. **Logs** - Check `scanner_activity.log` for debugging

## 🐛 Troubleshooting

### No desktop notifications?
- Windows: Notifications should work automatically
- Check if notifications are enabled in Windows Settings

### Email not working?
- Make sure you're using an **App Password**, not your regular password
- Enable "Less secure app access" if using older Gmail setup
- Check `scanner_activity.log` for error messages

### Telegram not working?
- Verify bot token and chat ID are correct
- Make sure you've started a conversation with your bot

### Scanner not running during market hours?
- Set `market_hours_only: false` in config.yaml for testing
- Market hours are 9:30 AM - 4:00 PM Eastern Time

## 📈 Understanding Alerts

When a stock triggers an alert, you'll see:
- **Ticker**: Stock symbol
- **Score**: How many criteria it meets (9-10)
- **VCP Stage**: Ready, Breakout, Contracting, or Extended
- **Price**: Current price
- **RS Rating**: Relative strength percentile

## 🎓 Next Steps

1. ✅ Test with `quick_test.py`
2. ✅ Configure email/Telegram in `config.yaml`
3. ✅ Run `verify_setup.py` to test notifications
4. ✅ Start continuous scanner with `run_automated_scanner.py`
5. ✅ Check results with `view_results.py`

## 🔄 Original Streamlit App

The original interactive web app still works:
```bash
streamlit run minervini_scanner.py
```

---

**Note**: This is for educational purposes. Not financial advice. Always do your own research before trading.
