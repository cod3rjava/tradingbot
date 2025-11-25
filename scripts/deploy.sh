#!/bin/bash

# Deployment script for production

set -e

echo "🚀 Deploying Trading Bot Platform..."

# Check if .env file exists
if [ ! -f "backend/.env" ]; then
    echo "⚠️  Warning: backend/.env not found. Creating from .env.example..."
    if [ -f "backend/.env.example" ]; then
        cp backend/.env.example backend/.env
        echo "✅ Created backend/.env. Please update it with your configuration."
    else
        echo "❌ backend/.env.example not found. Please create backend/.env manually."
        exit 1
    fi
fi

# Build and start services
echo "📦 Building and starting services..."
docker-compose -f docker-compose.prod.yml up -d --build

# Wait for services to be healthy
echo "⏳ Waiting for services to be ready..."
sleep 10

# Check health
echo "🏥 Checking service health..."
if curl -f http://localhost/health > /dev/null 2>&1; then
    echo "✅ Backend is healthy!"
else
    echo "⚠️  Backend health check failed. Check logs with: docker-compose -f docker-compose.prod.yml logs backend"
fi

if curl -f http://localhost > /dev/null 2>&1; then
    echo "✅ Frontend is healthy!"
else
    echo "⚠️  Frontend health check failed. Check logs with: docker-compose -f docker-compose.prod.yml logs frontend"
fi

echo ""
echo "✅ Deployment complete!"
echo ""
echo "🌐 Application is available at:"
echo "   Frontend: http://localhost"
echo "   API: http://localhost/api"
echo "   API Docs: http://localhost/api/docs"
echo ""
echo "📊 View logs:"
echo "   docker-compose -f docker-compose.prod.yml logs -f"
echo ""
echo "🛑 Stop services:"
echo "   docker-compose -f docker-compose.prod.yml down"

