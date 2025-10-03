# BTC/USD Trading Bot

An automated cryptocurrency trading system that uses Perplexity AI for market analysis and trading decisions, focusing exclusively on BTC/USD trading pair.

## Features

- **AI-Powered Analysis**: Uses Perplexity AI API for real-time market analysis and sentiment
- **Technical Indicators**: RSI, MACD, Bollinger Bands, Moving Averages
- **Risk Management**: Position sizing, stop-loss, take-profit, daily loss limits
- **Paper Trading**: Test strategies without risking real money
- **Live Trading**: Execute real trades on Binance (with proper configuration)
- **Performance Tracking**: Comprehensive statistics and reporting
- **Multi-Timeframe Analysis**: Analyze BTC across multiple timeframes

## Project Structure

```
btc-trading-bot/
├── src/
│   ├── data/           # Market data fetching and storage
│   ├── ai/             # Perplexity AI integration
│   ├── trading/        # Trading logic and execution
│   ├── utils/          # Utility functions
│   ├── monitoring/     # Performance monitoring
│   ├── ml/             # Machine learning enhancements
│   └── strategies/     # Trading strategies
├── tests/              # Unit tests
├── data/               # Database and data files
├── logs/               # Log files
├── models/             # ML models
└── main.py             # Main entry point
```

## Installation

1. **Clone the repository**
```bash
cd btc-trading-bot
```

2. **Create virtual environment**
```bash
python -m venv venv

# On Windows
venv\Scripts\activate

# On Linux/Mac
source venv/bin/activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment variables**
```bash
cp .env.example .env
# Edit .env with your API keys
```

## Configuration

Edit the `.env` file with your API keys:

```env
# Required for AI analysis
PERPLEXITY_API_KEY=your_perplexity_api_key

# Required for live trading (optional for paper trading)
BINANCE_API_KEY=your_binance_api_key
BINANCE_SECRET_KEY=your_binance_secret_key

# Trading mode
TRADING_MODE=paper  # or 'live'
INITIAL_BALANCE=10000
```

## Usage

### Paper Trading (Recommended for testing)

```bash
python main.py --mode paper
```

### Live Trading (Use with caution)

```bash
python main.py --mode live
```

### Run with custom configuration

```bash
python main.py --config custom_config.py
```

## Risk Management

The bot includes multiple layers of risk management:

- **Position Sizing**: Maximum 2% of portfolio per trade
- **Stop Loss**: 2% per trade
- **Take Profit**: 4% per trade
- **Daily Loss Limit**: 5% of portfolio
- **Emergency Stop**: 10% total portfolio loss
- **Confidence Threshold**: 70% minimum for trade execution

## Performance Targets

- Win Rate: 60-70%
- Profit Factor: >1.5
- Max Drawdown: <15%
- Monthly Return: 5-15%
- Sharpe Ratio: >1.0

## Development Phases

1. ✅ **Phase 1**: Foundation Setup
2. 🔄 **Phase 2**: Data Integration
3. ⏳ **Phase 3**: Perplexity AI Integration
4. ⏳ **Phase 4**: Basic Trading Logic
5. ⏳ **Phase 5**: Risk Management
6. ⏳ **Phase 6**: Paper Trading
7. ⏳ **Phase 7**: Live Trading
8. ⏳ **Phase 8**: Optimization & Scaling

## API Keys

### Perplexity AI
Get your API key from: https://www.perplexity.ai/settings/api

### Binance
1. Create account at https://www.binance.com
2. Enable API access in account settings
3. Start with testnet: https://testnet.binance.vision/

## Safety Notes

⚠️ **Important Safety Guidelines**:

1. **Start with Paper Trading**: Always test thoroughly before live trading
2. **Use Testnet First**: Use Binance testnet before real funds
3. **Start Small**: Begin with minimal position sizes
4. **Monitor Closely**: Watch the bot especially in first days
5. **Set Limits**: Configure appropriate risk limits
6. **API Security**: Never share API keys, use IP restrictions
7. **Backup**: Keep backups of configuration and data

## Monitoring

The bot provides real-time monitoring:

- Current positions and P&L
- Signal generation and confidence levels
- Performance statistics
- Risk metrics
- API connectivity status

## Logging

Logs are stored in `logs/trading_bot.log` with detailed information about:
- Trading signals and decisions
- Trade executions
- Performance metrics
- Errors and warnings

## Testing

Run tests with:
```bash
pytest tests/
```

## Contributing

This is a personal trading bot. Use at your own risk.

## Disclaimer

**IMPORTANT**: This trading bot is for educational purposes. Cryptocurrency trading carries significant risk. Never invest more than you can afford to lose. Past performance does not guarantee future results. The developers are not responsible for any financial losses.

## License

MIT License - See LICENSE file for details

## Support

For issues and questions, please check the documentation or create an issue in the repository.

## Roadmap

See `btc-trading-roadmap.md` for detailed development roadmap and implementation plan.

