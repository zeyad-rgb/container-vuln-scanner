#!/bin/bash

set -e

echo "🔨 Building and loading Docker images to KinD cluster"

CLUSTER_NAME="scanner-cluster"

# Check if KinD cluster exists
if ! kind get clusters | grep -q "^${CLUSTER_NAME}$"; then
    echo "❌ KinD cluster '$CLUSTER_NAME' not found. Please run ./scripts/setup-kind.sh first"
    exit 1
fi

# Build API image
echo "📦 Building API image..."
cd api
docker build -t scanner-api:latest .
kind load docker-image scanner-api:latest --name $CLUSTER_NAME
cd ..

# Build Worker image
echo "📦 Building Worker image..."
docker build -t scanner-worker:latest -f worker/Dockerfile .
kind load docker-image scanner-worker:latest --name $CLUSTER_NAME

# Build Dashboard image
echo "📦 Building Dashboard image..."
cd dashboard
docker build -t scanner-dashboard:latest .
kind load docker-image scanner-dashboard:latest --name $CLUSTER_NAME
cd ..

echo "✅ All images built and loaded successfully!"
echo ""
echo "📋 Next steps:"
echo "1. Deploy the application:"
echo "   kubectl apply -f k8s/"
echo ""
echo "2. Check pod status:"
echo "   kubectl get pods -n scanner"
echo ""

