# 🚀 Trading Bot Platform

A complete, production-grade trading bot platform with React frontend, FastAPI backend, Binance integration, automated strategies, backtesting, and alerts.

## ✨ Features

- **Manual Trading**: Place buy/sell orders with real-time price updates
- **Automated Bots**: Run multiple trading bots with different strategies
- **Strategy Engine**: 4 built-in strategies (SMA Crossover, RSI Mean Reversion, Grid Trading, Breakout)
- **Backtesting**: Test strategies on historical data with detailed performance metrics
- **Alerts**: Telegram and Web Push notifications for trades and bot events
- **Multiple Modes**: Paper Trading, Binance Testnet, Live Trading
- **Real-time Charts**: TradingView Lightweight Charts integration
- **WebSocket Support**: Live price streaming and bot logs

## 🏗️ Architecture

- **Frontend**: React + Vite + TailwindCSS + Zustand
- **Backend**: FastAPI + Python 3.11+ + AsyncIO
- **Infrastructure**: Docker + Docker Compose + Nginx
- **Trading**: Binance API (Testnet/Live) + Paper Trading Engine
- **Backtesting**: vectorbt
- **Alerts**: Telegram Bot API + Web Push

## 🚀 Quick Start

### Development

```bash
# Clone repository
git clone <repository-url>
cd tradingbot

# Start development environment
docker-compose up --build

# Access:
# Frontend: http://localhost:3000
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

### Production

```bash
# Deploy to production
chmod +x scripts/deploy.sh
./scripts/deploy.sh

# Access:
# Frontend: http://localhost
# Backend API: http://localhost/api
```

See [DEPLOYMENT.md](./DEPLOYMENT.md) for detailed deployment instructions.

## 📁 Project Structure

```
tradingbot/
├── frontend/          # React frontend application
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   └── stores/
│   └── Dockerfile
├── backend/           # FastAPI backend application
│   ├── core/          # Core configuration and models
│   ├── routes/        # API routes
│   ├── services/      # Business logic services
│   ├── strategies/    # Trading strategies
│   ├── bots/          # Bot management
│   ├── backtesting/   # Backtesting engine
│   └── Dockerfile
├── nginx/             # Nginx reverse proxy config
├── scripts/           # Build and deployment scripts
├── docker-compose.yml          # Development setup
└── docker-compose.prod.yml     # Production setup
```

## ⚙️ Configuration

### Environment Variables

Create `backend/.env`:

```env
# Trading Mode: papersim, testnet, live
MODE=papersim

# Binance API (for testnet/live)
BINANCE_API_KEY=
BINANCE_SECRET_KEY=

# Telegram Alerts (optional)
TELEGRAM_ENABLED=false
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=

# Web Push (optional)
VAPID_PUBLIC_KEY=
VAPID_PRIVATE_KEY=
```

See `backend/.env.example` for all available options.

## 📖 Documentation

- [Deployment Guide](./DEPLOYMENT.md) - Production deployment instructions
- [API Documentation](http://localhost:8000/docs) - Interactive API docs (when running)

## 🎯 Usage

### Manual Trading

1. Navigate to "Manual Trading" page
2. Select symbol (e.g., BTCUSDT)
3. Choose order type (Market/Limit)
4. Enter quantity and place order
5. Monitor orders and trades in real-time

### Automated Bots

1. Navigate to "Bots" page
2. Click "Create Bot"
3. Select strategy and configure parameters
4. Set symbol, interval, and capital
5. Start bot and monitor live logs

### Backtesting

1. Navigate to "Backtesting" page
2. Select strategy
3. Configure parameters
4. Set symbol, interval, and initial capital
5. Run backtest and view results

### Alerts

1. Navigate to "Alerts" page
2. Configure Telegram (optional) or Web Push
3. Test alerts
4. Receive notifications for trades and bot events

## 🔒 Security

- All API keys stored in environment variables
- CORS configured for allowed origins
- Rate limiting via Nginx
- Input validation on all endpoints
- Error handling without exposing internals

## 🧪 Testing

### Development Testing

```bash
# Start services
docker-compose up

# Test API
curl http://localhost:8000/health

# Test frontend
curl http://localhost:3000
```

### Production Testing

```bash
# Deploy
docker-compose -f docker-compose.prod.yml up -d

# Test endpoints
curl http://localhost/api/health
curl http://localhost
```

## 📊 Monitoring

- Health checks: `http://localhost/api/health`
- Service logs: `docker-compose logs -f [service]`
- Resource usage: `docker stats`

## 🛠️ Development

### Adding a New Strategy

1. Create file in `backend/strategies/`
2. Extend `BaseStrategy` class
3. Implement `generate_signal()` method
4. Register in `backend/routes/strategies.py`

### Adding a New Alert Channel

1. Create service in `backend/services/`
2. Implement alert sending methods
3. Register in `backend/services/alerts_manager.py`
4. Add configuration to `backend/core/config.py`

## 📝 License

[Your License Here]

## 🤝 Contributing

[Contributing Guidelines]

## 🆘 Support

For issues or questions:
1. Check [DEPLOYMENT.md](./DEPLOYMENT.md)
2. Review logs: `docker-compose logs`
3. Check API docs: `http://localhost:8000/docs`

---

**Built with ❤️ using React, FastAPI, and Docker**
