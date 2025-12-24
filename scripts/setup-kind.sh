#!/bin/bash

set -e

echo "🚀 Setting up KinD cluster for Container Vulnerability Scanner"

# Check if KinD is installed
if ! command -v kind &> /dev/null; then
    echo "❌ KinD is not installed. Please install it first:"
    echo "   curl -Lo ./kind https://kind.sigs.k8s.io/dl/v0.20.0/kind-linux-amd64"
    echo "   chmod +x ./kind"
    echo "   sudo mv ./kind /usr/local/bin/kind"
    exit 1
fi

# Check if kubectl is installed
if ! command -v kubectl &> /dev/null; then
    echo "❌ kubectl is not installed. Please install it first."
    exit 1
fi

# Create KinD cluster
CLUSTER_NAME="scanner-cluster"

echo "📦 Creating KinD cluster: $CLUSTER_NAME"
kind create cluster --name $CLUSTER_NAME --config - <<EOF
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
nodes:
- role: control-plane
  kubeadmConfigPatches:
  - |
    kind: InitConfiguration
    nodeRegistration:
      kubeletExtraArgs:
        node-labels: "ingress-ready=true"
  extraPortMappings:
  - containerPort: 80
    hostPort: 80
    protocol: TCP
  - containerPort: 443
    hostPort: 443
    protocol: TCP
  - containerPort: 30080
    hostPort: 30080
    protocol: TCP
EOF

echo "⏳ Waiting for cluster to be ready..."
kubectl wait --for=condition=Ready node --all --timeout=300s

# Install NGINX Ingress Controller
echo "🌐 Installing NGINX Ingress Controller..."
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/main/deploy/static/provider/kind/deploy.yaml
kubectl wait --namespace ingress-nginx \
  --for=condition=ready pod \
  --selector=app.kubernetes.io/component=controller \
  --timeout=300s

# Install ArgoCD
echo "🔄 Installing ArgoCD..."
kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml

echo "⏳ Waiting for ArgoCD to be ready..."
kubectl wait --for=condition=available deployment argocd-server -n argocd --timeout=300s

# Get ArgoCD admin password
echo ""
echo "✅ Cluster setup complete!"
echo ""
echo "📋 Next steps:"
echo "1. Get ArgoCD admin password:"
echo "   kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath=\"{.data.password}\" | base64 -d"
echo ""
echo "2. Port forward ArgoCD server:"
echo "   kubectl port-forward svc/argocd-server -n argocd 8080:443"
echo ""
echo "3. Access ArgoCD UI at: https://localhost:8080"
echo "   Username: admin"
echo ""
echo "4. Build and load Docker images:"
echo "   ./scripts/build-and-load-images.sh"
echo ""
echo "5. Deploy application:"
echo "   kubectl apply -f k8s/"
echo "   OR use ArgoCD to sync from Git repository"
echo ""

