#!/usr/bin/env bash
set -e

echo "==========================================="
echo " AI Data Governance Copilot - Deployment"
echo "==========================================="

echo "1. Pulling latest code..."
git pull origin main || echo "Not a git repository, skipping pull."

echo "2. Building Docker images..."
docker-compose build

echo "3. Starting services (detached mode)..."
docker-compose up -d

echo "4. Checking service health..."
sleep 10
docker-compose ps

echo "==========================================="
echo " Deployment Complete!"
echo " Access the frontend at: http://localhost:3000"
echo " Access Grafana metrics at: http://localhost:3001"
echo "==========================================="
