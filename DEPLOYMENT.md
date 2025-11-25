# 🚀 Trading Bot Platform - Deployment Guide

## Production Deployment

This guide covers deploying the Trading Bot Platform to production.

---

## 📋 Prerequisites

- Docker and Docker Compose installed
- At least 2GB RAM available
- Ports 80, 443 (and optionally 3000, 8000) available

---

## 🔧 Configuration

### 1. Environment Variables

Create `backend/.env` file with your configuration:

```env
# Trading Mode
MODE=papersim  # or testnet, live

# Binance API (for testnet/live mode)
BINANCE_API_KEY=your_api_key
BINANCE_SECRET_KEY=your_secret_key

# Telegram Alerts (optional)
TELEGRAM_ENABLED=false
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=

# Web Push (optional)
VAPID_PUBLIC_KEY=
VAPID_PRIVATE_KEY=
VAPID_SUBJECT=mailto:admin@tradingbot.com

# API Configuration
API_URL=http://localhost/api
```

### 2. SSL Certificates (Optional for HTTPS)

For HTTPS, place your SSL certificates in `nginx/ssl/`:
- `cert.pem` - SSL certificate
- `key.pem` - Private key

Then uncomment the HTTPS server block in `nginx/nginx.conf`.

---

## 🚀 Quick Start

### Development Mode

```bash
# Start development environment
docker-compose up --build

# Access:
# Frontend: http://localhost:3000
# Backend: http://localhost:8000
```

### Production Mode

```bash
# Build and deploy
chmod +x scripts/deploy.sh
./scripts/deploy.sh

# Or manually:
docker-compose -f docker-compose.prod.yml up -d --build

# Access:
# Frontend: http://localhost
# Backend API: http://localhost/api
```

---

## 📦 Build Scripts

### Build Only

```bash
chmod +x scripts/build.sh
./scripts/build.sh
```

### Deploy

```bash
chmod +x scripts/deploy.sh
./scripts/deploy.sh
```

---

## 🔍 Health Checks

### Check Service Status

```bash
# All services
docker-compose -f docker-compose.prod.yml ps

# Backend health
curl http://localhost/api/health

# Frontend
curl http://localhost
```

### View Logs

```bash
# All logs
docker-compose -f docker-compose.prod.yml logs -f

# Specific service
docker-compose -f docker-compose.prod.yml logs -f backend
docker-compose -f docker-compose.prod.yml logs -f frontend
docker-compose -f docker-compose.prod.yml logs -f nginx
```

---

## 🔒 Security Considerations

### Production Checklist

- [ ] Change default passwords/API keys
- [ ] Enable HTTPS with valid SSL certificates
- [ ] Set `MODE=live` only when ready for real trading
- [ ] Configure firewall rules
- [ ] Set up rate limiting (already configured in Nginx)
- [ ] Enable API documentation only in development
- [ ] Review CORS settings
- [ ] Set up monitoring and alerts
- [ ] Regular backups of configuration

### Environment Variables Security

- Never commit `.env` files to version control
- Use secrets management in production (Docker Secrets, Kubernetes Secrets, etc.)
- Rotate API keys regularly
- Use different keys for testnet and live trading

---

## 📊 Monitoring

### Health Endpoints

- Backend: `http://localhost/api/health`
- Frontend: `http://localhost` (returns 200 if healthy)

### Logs Location

- Backend logs: Docker container logs
- Frontend logs: Docker container logs
- Nginx logs: Docker container logs

### Resource Usage

```bash
# Check resource usage
docker stats

# Check disk usage
docker system df
```

---

## 🔄 Updates and Maintenance

### Update Application

```bash
# Pull latest code
git pull

# Rebuild and restart
docker-compose -f docker-compose.prod.yml up -d --build
```

### Backup Configuration

```bash
# Backup .env file
cp backend/.env backend/.env.backup
```

### Clean Up

```bash
# Stop and remove containers
docker-compose -f docker-compose.prod.yml down

# Remove unused images
docker image prune -a

# Remove unused volumes
docker volume prune
```

---

## 🐛 Troubleshooting

### Services Won't Start

1. Check logs: `docker-compose -f docker-compose.prod.yml logs`
2. Verify ports are not in use: `netstat -tulpn | grep -E '80|443|3000|8000'`
3. Check Docker resources: `docker system df`

### Backend Errors

1. Check backend logs: `docker-compose -f docker-compose.prod.yml logs backend`
2. Verify environment variables in `backend/.env`
3. Check database connections (if applicable)

### Frontend Not Loading

1. Check frontend logs: `docker-compose -f docker-compose.prod.yml logs frontend`
2. Verify Nginx is running: `docker-compose -f docker-compose.prod.yml ps nginx`
3. Check Nginx logs: `docker-compose -f docker-compose.prod.yml logs nginx`

### Nginx Errors

1. Check Nginx configuration: `docker-compose -f docker-compose.prod.yml exec nginx nginx -t`
2. View Nginx logs: `docker-compose -f docker-compose.prod.yml logs nginx`
3. Verify upstream services are running

---

## 📚 Additional Resources

- [Docker Documentation](https://docs.docker.com/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [React Documentation](https://react.dev/)
- [Nginx Documentation](https://nginx.org/en/docs/)

---

## 🆘 Support

For issues or questions:
1. Check logs first
2. Review this documentation
3. Check GitHub issues (if applicable)
4. Contact support

---

**Last Updated:** 2025-01-22

