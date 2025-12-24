# Quick Start Guide

## 🚀 Docker Compose (Fastest Way)

```bash
# Build and start all services
docker-compose up --build

# In another terminal, test the API
curl -X POST "http://localhost:8000/scan?image_name=nginx:latest"
curl http://localhost:8000/history
```

Access:
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## ☸️ Kubernetes with KinD

### 1. Setup KinD Cluster
```bash
./scripts/setup-kind.sh
```

### 2. Build and Load Images
```bash
./scripts/build-and-load-images.sh
```

### 3. Deploy Application
```bash
kubectl apply -f k8s/
```

### 4. Check Status
```bash
kubectl get pods -n scanner
kubectl get svc -n scanner
```

### 5. Access Dashboard
```bash
# Port forward dashboard
kubectl port-forward -n scanner svc/scanner-dashboard 3000:80

# Access at http://localhost:3000
```

### 6. Test API
```bash
# Port forward API
kubectl port-forward -n scanner svc/scanner-api 8000:8000

# Test
curl -X POST "http://localhost:8000/scan?image_name=nginx:latest"
```

## 🔄 ArgoCD Setup

### 1. Get ArgoCD Password
```bash
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d
```

### 2. Port Forward ArgoCD
```bash
kubectl port-forward svc/argocd-server -n argocd 8080:443
```

### 3. Access ArgoCD UI
- URL: https://localhost:8080
- Username: `admin`
- Password: (from step 1)

### 4. Update Git Repository URL
Edit `argocd/app.yaml` and update the `repoURL` field with your Git repository.

### 5. Apply ArgoCD Application
```bash
kubectl apply -f argocd/app-project.yaml
kubectl apply -f argocd/app.yaml
```

## 📝 Common Commands

### View Logs
```bash
# Docker Compose
docker-compose logs -f api
docker-compose logs -f worker

# Kubernetes
kubectl logs -n scanner deployment/scanner-api -f
kubectl logs -n scanner deployment/scanner-worker -f
```

### Restart Services
```bash
# Docker Compose
docker-compose restart api worker

# Kubernetes
kubectl rollout restart deployment/scanner-api -n scanner
kubectl rollout restart deployment/scanner-worker -n scanner
```

### Clean Up
```bash
# Docker Compose
docker-compose down -v

# Kubernetes
kubectl delete namespace scanner
kind delete cluster --name scanner-cluster
```

## 🐛 Troubleshooting

### Worker not scanning
- Check worker logs
- Verify database connection
- Ensure Docker is accessible (for Docker-in-Docker)

### Dashboard not loading
- Check API URL in browser console
- Verify CORS settings
- Check API is running and accessible

### Database connection errors
- Verify PostgreSQL is running
- Check connection string format
- Ensure database credentials are correct

