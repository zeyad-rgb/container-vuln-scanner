# ArgoCD GitOps Deployment Guide

## Quick Start (5 minutes)

### Prerequisites
```bash
# Install kubectl
curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
chmod +x kubectl
sudo mv kubectl /usr/local/bin/

# Install ArgoCD CLI
curl -sSL -o /usr/local/bin/argocd https://github.com/argoproj/argo-cd/releases/latest/download/argocd-linux-amd64
chmod +x /usr/local/bin/argocd
```

### Step 1: Install ArgoCD (2 minutes)
```bash
# Create namespace and install
kubectl create namespace argocd
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml

# Wait for deployment
kubectl rollout status deployment/argocd-application-controller -n argocd
```

### Step 2: Configure Repository Access (1 minute)
```bash
# Using Personal Access Token (GitHub)
argocd repo add https://github.com/YOUR_USERNAME/container-vuln-scanner.git \
  --username YOUR_USERNAME \
  --password YOUR_PERSONAL_ACCESS_TOKEN

# Verify repository
argocd repo list
```

### Step 3: Create Application (1 minute)
```bash
# Apply ArgoCD Application manifest
kubectl apply -f argocd/app.yaml -n argocd

# Verify application created
argocd app list
```

### Step 4: Start Deployment (1 minute)
```bash
# Sync application
argocd app sync container-vuln-scanner

# Watch deployment
argocd app wait container-vuln-scanner

# Check status
argocd app get container-vuln-scanner
```

---

## GitOps Workflow

### Deploy New Version
```bash
# 1. Update image in k8s/api.yaml
# 2. Commit and push to main branch
git add .
git commit -m "Update API image to v1.2.0"
git push origin main

# 3. ArgoCD automatically syncs (or manually):
argocd app sync container-vuln-scanner
```

### Rollback to Previous Version
```bash
# View history
argocd app history container-vuln-scanner

# Rollback
argocd app rollback container-vuln-scanner 1

# Or sync to specific revision
git log --oneline
argocd app sync container-vuln-scanner --revision <commit-hash>
```

### Check Deployment Status
```bash
# Overall status
argocd app get container-vuln-scanner

# Watch real-time sync
argocd app wait container-vuln-scanner --sync

# Check individual resources
kubectl get pods -n scanner
kubectl describe pod -l app=api -n scanner
```

---

## Access Dashboard

### Port Forwarding (Local Access)
```bash
# Terminal 1: Get admin password
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d

# Terminal 2: Port forward
kubectl port-forward svc/argocd-server -n argocd 8080:443

# Open browser: https://localhost:8080
# Username: admin
# Password: (from first command)
```

### Production Access (Ingress)
```bash
# Install Ingress Controller
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/main/deploy/static/provider/cloud/deploy.yaml

# Create Ingress for ArgoCD
kubectl apply -f - <<EOF
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: argocd
  namespace: argocd
spec:
  ingressClassName: nginx
  rules:
  - host: argocd.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: argocd-server
            port:
              number: 443
  tls:
  - hosts:
    - argocd.example.com
    secretName: argocd-tls
EOF

# Update /etc/hosts or DNS
# 127.0.0.1 argocd.example.com

# Access: https://argocd.example.com
```

---

## Common Tasks

### Add New User
```bash
# Create local user
argocd account create deployer

# Assign role
kubectl patch configmap argocd-rbac-cm -n argocd \
  --type merge \
  -p '{"data":{"policy.csv":"g, deployer, role:scanner-developer\n"}}'

# Generate token
argocd account generate-token deployer
```

### Enable Auto-Sync
```bash
# Set auto-sync policy
argocd app set container-vuln-scanner \
  --sync-policy automated \
  --auto-prune \
  --self-heal

# View sync policy
argocd app get container-vuln-scanner | grep -A 5 "Sync Policy"
```

### Configure Webhooks
```bash
# Get webhook URL
WEBHOOK_URL=$(kubectl get svc argocd-server -n argocd -o jsonpath='{.status.loadBalancer.ingress[0].hostname}')
echo "Webhook URL: $WEBHOOK_URL/api/webhook"

# Add to GitHub:
# Settings > Webhooks > Add webhook
# Payload URL: https://<argocd-server>/api/webhook
# Content type: application/json
# Events: push
```

### Monitor Deployments
```bash
# Watch application events
kubectl get events -n scanner --sort-by='.lastTimestamp'

# Check application logs
kubectl logs -n argocd -l app.kubernetes.io/name=argocd-application-controller -f

# View resource sync details
kubectl describe application container-vuln-scanner -n argocd
```

---

## Troubleshooting

### Application Won't Sync
```bash
# Check status
argocd app get container-vuln-scanner

# View logs
kubectl logs -n argocd -l app.kubernetes.io/name=argocd-application-controller

# Manual force sync
argocd app sync container-vuln-scanner --force

# Check Git connection
argocd repo get https://github.com/YOUR_USERNAME/container-vuln-scanner.git
```

### Repository Connection Failed
```bash
# Test SSH key (if using SSH)
ssh -T git@github.com

# Regenerate repository credentials
argocd repo rm https://github.com/YOUR_USERNAME/container-vuln-scanner.git
argocd repo add https://github.com/YOUR_USERNAME/container-vuln-scanner.git \
  --username YOUR_USERNAME \
  --password YOUR_NEW_TOKEN
```

### Namespace Not Created
```bash
# Ensure CreateNamespace is enabled
argocd app set container-vuln-scanner \
  --sync-option CreateNamespace=true

# Manually create namespace
kubectl create namespace scanner

# Retry sync
argocd app sync container-vuln-scanner
```

---

## Integration with CI/CD

### GitHub Actions Example
```yaml
name: Deploy to ArgoCD

on:
  push:
    branches: [main]
    paths:
      - 'k8s/**'
      - '.github/workflows/deploy.yml'

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Validate Kubernetes Manifests
        run: |
          kubectl apply -f k8s/ --dry-run=client
      
      - name: Trigger ArgoCD Sync
        env:
          ARGOCD_SERVER: argocd.example.com
          ARGOCD_AUTH_TOKEN: ${{ secrets.ARGOCD_TOKEN }}
        run: |
          argocd app sync container-vuln-scanner --wait
          argocd app wait container-vuln-scanner
```

### GitLab CI/CD Example
```yaml
deploy:
  stage: deploy
  image: argoproj/argocd:latest
  script:
    - argocd app sync container-vuln-scanner --wait
    - argocd app wait container-vuln-scanner
  only:
    - main
  variables:
    ARGOCD_SERVER: argocd.example.com
    ARGOCD_AUTH_TOKEN: $ARGOCD_TOKEN
```

---

## Best Practices

✅ **Do:**
- Use version control for all configuration
- Implement code review before merging
- Monitor ArgoCD dashboard regularly
- Use RBAC for access control
- Backup application definitions
- Test changes in staging first
- Document deployment procedures
- Use kustomize/helm for configurations

❌ **Don't:**
- Manually apply Kubernetes manifests
- Make direct cluster changes
- Commit secrets to Git
- Use admin credentials for CI/CD
- Skip monitoring of deployments
- Deploy directly from local machine
- Ignore ArgoCD sync failures
- Use latest image tags without versioning

---

## References

- [ArgoCD Official Docs](https://argo-cd.readthedocs.io/)
- [Container Vuln Scanner README](../README.md)
- [Kubernetes Documentation](https://kubernetes.io/docs/)
- [GitOps Best Practices](https://www.gitops.tech/)

---

**Need Help?**
- Check [ARGOCD_SETUP.md](./ARGOCD_SETUP.md) for detailed configuration
- Review [PROJECT_STATUS.md](../PROJECT_STATUS.md) for project overview
- Contact: YOUR_EMAIL
