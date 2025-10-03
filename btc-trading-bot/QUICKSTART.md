# Quick Start Guide

## Prerequisites

- Python 3.8 or higher
- Perplexity AI API key (required)
- Binance API keys (optional for paper trading, required for live trading)

## Installation

### 1. Navigate to the project directory
```bash
cd btc-trading-bot
```

### 2. Create and activate virtual environment

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**Linux/Mac:**
```bash
python -m venv venv
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables
```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your API keys
# On Windows: notepad .env
# On Linux/Mac: nano .env
```

**Required configuration in .env:**
```env
PERPLEXITY_API_KEY=your_perplexity_api_key_here
TRADING_MODE=paper
INITIAL_BALANCE=10000
```

## Getting API Keys

### Perplexity AI API Key
1. Go to https://www.perplexity.ai/settings/api
2. Sign up or log in
3. Generate an API key
4. Copy the key to your `.env` file

### Binance API Keys (Optional for Paper Trading)
1. Create account at https://www.binance.com
2. For testing, use testnet: https://testnet.binance.vision/
3. Generate API keys in account settings
4. Add to `.env` file

## Running the Bot

### Test Connections
```bash
python main.py --test
```

This will verify:
- ✅ Binance exchange connection
- ✅ Perplexity AI API connection

### Start Paper Trading
```bash
python main.py --mode paper
```

The bot will:
1. Fetch real-time BTC/USD market data
2. Calculate technical indicators
3. Get AI analysis from Perplexity
4. Generate trading signals
5. Execute paper trades (simulated)
6. Display performance metrics

### View Performance Report
```bash
python main.py --report
```

## Understanding the Output

### Trading Signals
```
📊 Trading Iteration #1
Current BTC Price: $45,234.56
Decision: OPEN_POSITION
```

### Position Opened
```
📈 PAPER TRADE OPENED
  Side: BUY
  Amount: 0.044123 BTC
  Entry: $45,234.56
  Stop Loss: $44,329.67
  Take Profit: $47,043.94
  Confidence: 75.23%
```

### Position Closed
```
📊 PAPER TRADE CLOSED
  P&L: +$89.45 (+2.01%)
  Reason: TAKE_PROFIT
  New Balance: $10,089.45
```

### Live Status
```
🔴 LIVE STATUS
Current BTC Price:  $45,456.78
Balance (USD):      $9,800.00
Portfolio Value:    $10,089.45
Total Return:       +0.89%
```

## Configuration Options

Edit `src/config.py` to customize:

### Risk Management
```python
MAX_POSITION_SIZE = 0.02      # 2% per trade
STOP_LOSS_PCT = 0.02          # 2% stop loss
TAKE_PROFIT_PCT = 0.04        # 4% take profit
MAX_DAILY_LOSS = 0.05         # 5% daily loss limit
```

### Trading Parameters
```python
ANALYSIS_INTERVAL = 300       # 5 minutes between analyses
CONFIDENCE_THRESHOLD = 0.7    # 70% minimum confidence
```

### Signal Weights
```python
AI_SIGNAL_WEIGHT = 0.6        # 60% AI
TECHNICAL_SIGNAL_WEIGHT = 0.4 # 40% Technical
```

## Monitoring

### Real-time Monitoring
The bot displays:
- Current BTC price
- Active positions
- Unrealized P&L
- Balance and portfolio value

### Performance Metrics
Every 10 iterations, the bot shows:
- Total return
- Win rate
- Profit factor
- Max drawdown
- Sharpe ratio

### Logs
All activity is logged to: `logs/trading_bot.log`

## Safety Features

### Risk Management
- ✅ Position size limits (2% default)
- ✅ Stop loss on every trade (2% default)
- ✅ Daily loss limits (5% default)
- ✅ Consecutive loss protection
- ✅ Emergency shutdown (10% total loss)

### Confidence Filtering
- Only trades with ≥70% confidence are executed
- Low confidence signals are rejected

### Volatility Protection
- Reduces confidence during high volatility
- Blocks trades during extreme market conditions

## Troubleshooting

### "PERPLEXITY_API_KEY is not set"
- Make sure you created `.env` file from `.env.example`
- Verify your API key is correct
- Check for extra spaces or quotes

### "Exchange connection failed"
- Check your internet connection
- Verify Binance API keys (if using live mode)
- Try using testnet mode first

### "Signal confidence too low"
- This is normal - the bot is being cautious
- Wait for better trading opportunities
- Consider adjusting `CONFIDENCE_THRESHOLD` in config

### No trades being executed
- Market conditions may not meet criteria
- Check if daily loss limit was reached
- Review logs in `logs/trading_bot.log`

## Next Steps

### 1. Paper Trading (Recommended)
- Run for at least 2-3 weeks
- Monitor performance metrics
- Adjust parameters as needed

### 2. Optimize Settings
- Tune risk parameters
- Adjust signal weights
- Experiment with timeframes

### 3. Live Trading (Advanced)
- Only after successful paper trading
- Start with small positions
- Use Binance testnet first
- Gradually increase position sizes

## Support

For issues or questions:
1. Check the logs: `logs/trading_bot.log`
2. Review the full documentation: `README.md`
3. Check the roadmap: `btc-trading-roadmap.md`

## Important Reminders

⚠️ **ALWAYS START WITH PAPER TRADING**
⚠️ **NEVER INVEST MORE THAN YOU CAN AFFORD TO LOSE**
⚠️ **PAST PERFORMANCE DOES NOT GUARANTEE FUTURE RESULTS**
⚠️ **CRYPTOCURRENCY TRADING IS HIGH RISK**

## Example Session

```bash
# 1. Activate environment
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac

# 2. Test connections
python main.py --test

# 3. Start paper trading
python main.py --mode paper

# 4. Let it run for a while (Ctrl+C to stop)

# 5. View performance report
python main.py --report
```

Happy Trading! 🚀📈

