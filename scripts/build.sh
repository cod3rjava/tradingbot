#!/bin/bash

# Build script for production deployment

set -e

echo "🚀 Building Trading Bot Platform for Production..."

# Check if docker-compose is available
if ! command -v docker-compose &> /dev/null; then
    echo "❌ docker-compose not found. Please install Docker Compose."
    exit 1
fi

# Build production images
echo "📦 Building Docker images..."
docker-compose -f docker-compose.prod.yml build --no-cache

echo "✅ Build complete!"
echo ""
echo "To start the application:"
echo "  docker-compose -f docker-compose.prod.yml up -d"
echo ""
echo "To view logs:"
echo "  docker-compose -f docker-compose.prod.yml logs -f"
echo ""
echo "To stop the application:"
echo "  docker-compose -f docker-compose.prod.yml down"

