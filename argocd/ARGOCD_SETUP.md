# ArgoCD GitOps Setup Guide

## 📋 Overview

This guide provides comprehensive instructions for setting up and managing the Container Vulnerability Scanner using ArgoCD for GitOps-based deployment automation.

## 🎯 Prerequisites

- Kubernetes cluster (1.20+)
- `kubectl` CLI tool
- Git repository (GitHub, GitLab, etc.)
- Domain for ArgoCD UI (optional but recommended)
- ArgoCD CLI (optional, for advanced operations)

## 🚀 Installation Steps

### 1. Install ArgoCD

```bash
# Create argocd namespace
kubectl create namespace argocd

# Install ArgoCD
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml

# Wait for ArgoCD to be ready
kubectl wait --for=condition=ready pod -l app.kubernetes.io/name=argocd-server -n argocd --timeout=300s
```

### 2. Access ArgoCD UI

```bash
# Port forward to access UI locally
kubectl port-forward svc/argocd-server -n argocd 8080:443

# In another terminal, get the initial admin password
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d

# Access UI at https://localhost:8080
# Username: admin
# Password: (from above command)
```

### 3. Update Initial Password

```bash
# Use the ArgoCD CLI to change password
argocd account update-password

# Or use kubectl to set a new password
kubectl -n argocd patch secret argocd-secret -p '{"data": {"admin.password": "'$(bcrypt_hash new_password)'"}}'
```

### 4. Configure Git Repository Access

#### For Public Repository:
```bash
argocd repo add https://github.com/YOUR_USERNAME/container-vuln-scanner.git \
  --username <username> \
  --password <personal-access-token>
```

#### For Private Repository with SSH:
```bash
# Generate SSH key if you don't have one
ssh-keygen -t rsa -b 4096 -f ~/.ssh/argocd

# Add public key to GitHub/GitLab repository settings

# Register repository with ArgoCD
argocd repo add git@github.com:YOUR_USERNAME/container-vuln-scanner.git \
  --ssh-private-key-path ~/.ssh/argocd
```

### 5. Create Application

#### Option A: Using kubectl
```bash
kubectl apply -f - <<EOF
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: container-vuln-scanner
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/YOUR_USERNAME/container-vuln-scanner.git
    targetRevision: main
    path: k8s
  destination:
    server: https://kubernetes.default.svc
    namespace: scanner
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
    syncOptions:
      - CreateNamespace=true
    retry:
      limit: 5
      backoff:
        duration: 5s
        factor: 2
        maxDuration: 3m
EOF
```

#### Option B: Using ArgoCD CLI
```bash
argocd app create container-vuln-scanner \
  --repo https://github.com/YOUR_USERNAME/container-vuln-scanner.git \
  --path k8s \
  --dest-server https://kubernetes.default.svc \
  --dest-namespace scanner \
  --project default
```

### 6. Configure Sync Policy

```bash
# Enable automatic sync
argocd app set container-vuln-scanner \
  --sync-policy automated \
  --auto-prune \
  --self-heal

# Set retry policy
argocd app set container-vuln-scanner \
  --retry-limit 5 \
  --retry-backoff-duration 5s \
  --retry-backoff-max-duration 3m
```

## 📊 GitOps Workflow

### Deployment Flow

```
Git Repository
    ↓ (Push to main)
    ↓
GitHub Actions / CI
    ↓ (Tests pass)
    ↓
ArgoCD
    ↓ (Detects change)
    ↓
Kubernetes Cluster
    ↓
Updated Application
```

### Making Changes

1. **Update Code/Configuration**
   ```bash
   git checkout -b feature/new-feature
   # Make changes to files
   git add .
   git commit -m "Add new feature"
   ```

2. **Push to Repository**
   ```bash
   git push origin feature/new-feature
   ```

3. **Create Pull Request**
   - Merge to `main` branch
   - Optionally requires approvals

4. **ArgoCD Detects Change**
   - Monitors repository for changes every 3 minutes
   - Or trigger webhook for immediate sync

5. **Automatic Deployment**
   - Applies changes to Kubernetes
   - Prunes removed resources
   - Self-heals if manual changes detected

## 🔄 Sync Operations

### Manual Sync
```bash
# Sync application
argocd app sync container-vuln-scanner

# Force full sync
argocd app sync container-vuln-scanner --force

# Sync specific resource
argocd app sync container-vuln-scanner --resource apps:Deployment:api
```

### Check Sync Status
```bash
# View application status
argocd app get container-vuln-scanner

# Watch sync progress
argocd app wait container-vuln-scanner

# View resource sync status
kubectl get application container-vuln-scanner -n argocd -o yaml
```

### Rollback Deployment
```bash
# List deployment history
argocd app history container-vuln-scanner

# Rollback to previous revision
argocd app rollback container-vuln-scanner 0

# Rollback to specific revision
argocd app rollback container-vuln-scanner 2
```

## 🔐 Security Configuration

### RBAC Setup

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: scanner-deployer
  namespace: argocd
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: scanner-deployer
rules:
- apiGroups: ["*"]
  resources: ["*"]
  verbs: ["*"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: scanner-deployer
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: scanner-deployer
subjects:
- kind: ServiceAccount
  name: scanner-deployer
  namespace: argocd
```

### Create ArgoCD User

```bash
# Add local user
argocd account create scanner-admin

# Generate API token
argocd account generate-token scanner-admin

# Grant permissions
argocd appproject add-source default https://github.com/YOUR_USERNAME/container-vuln-scanner.git
argocd appproject allow-cluster-resource default '*' '*'
argocd appproject allow-namespace-resource default '*' '*'
```

### Secret Management

```bash
# Create sealed secrets for sensitive data
kubectl apply -f - <<EOF
apiVersion: v1
kind: Secret
metadata:
  name: scanner-secrets
  namespace: scanner
type: Opaque
stringData:
  db-password: your-secure-password
  api-key: your-api-key
EOF

# Reference in application manifests
valueFrom:
  secretKeyRef:
    name: scanner-secrets
    key: db-password
```

## 📢 Notifications & Monitoring

### Slack Notifications

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: argocd-notifications-cm
  namespace: argocd
data:
  service.slack: |
    token: $slack-token
  template.app-deployed: |
    message: |
      Container Scanner {{.app.metadata.name}} deployment status is {{.app.status.operationState.phase}}.
      Sync Result:
      {{range $index, $c := .app.status.resources}}
        • {{$c.kind}}/{{$c.name}}
      {{end}}
  trigger.on-deployed: |
    - when: app.status.operationState.phase in ['Succeeded'] and app.status.health.status == 'Healthy'
      send: [app-deployed]
```

### Prometheus Metrics

ArgoCD exposes metrics on port 8083. Configure Prometheus scrape config:

```yaml
scrape_configs:
  - job_name: argocd
    static_configs:
      - targets: ['argocd-metrics:8083']
```

## 🛠️ Troubleshooting

### Application Not Syncing

```bash
# Check application status
kubectl describe application container-vuln-scanner -n argocd

# View detailed sync logs
argocd app logs container-vuln-scanner --follow

# Check controller logs
kubectl logs -n argocd -l app.kubernetes.io/name=argocd-application-controller
```

### Repository Connection Issues

```bash
# Test repository connection
argocd repo get https://github.com/YOUR_USERNAME/container-vuln-scanner.git

# Re-add repository
argocd repo rm https://github.com/YOUR_USERNAME/container-vuln-scanner.git
argocd repo add https://github.com/YOUR_USERNAME/container-vuln-scanner.git \
  --username <username> \
  --password <token>
```

### Sync Policy Issues

```bash
# View sync policy
argocd app get container-vuln-scanner | grep -A 10 "Sync Policy"

# Disable auto-sync if needed
argocd app set container-vuln-scanner --sync-policy none

# Re-enable auto-sync
argocd app set container-vuln-scanner \
  --sync-policy automated \
  --auto-prune \
  --self-heal
```

### Namespace Creation Issues

```bash
# Ensure CreateNamespace is enabled
kubectl patch application container-vuln-scanner -n argocd \
  --type=json \
  -p='[{"op":"add","path":"/spec/syncPolicy/syncOptions/-","value":"CreateNamespace=true"}]'
```

## 📈 Performance Tuning

### Reduce Sync Frequency

```bash
kubectl patch configmap argocd-cmd-params-cm -n argocd \
  -p '{"data":{"application.instanceLabelKey":"argocd.argoproj.io/instance","timeout.reconciliation":"300s"}}'
```

### Increase Resource Limits

```bash
# Edit ArgoCD controller statefulset
kubectl edit statefulset argocd-application-controller -n argocd

# Update resources:
# resources:
#   requests:
#     cpu: 250m
#     memory: 512Mi
#   limits:
#     cpu: 500m
#     memory: 1Gi
```

### Enable Webhook

```bash
# Get ArgoCD API server address
kubectl get service argocd-server -n argocd

# Configure webhook in GitHub:
# Payload URL: https://<argocd-server>/api/webhook
# Content type: application/json
# Events: Push events
```

## 🔄 Best Practices

1. **Use Kustomize or Helm** for environment-specific configurations
2. **Implement Code Review Process** before merging to main
3. **Monitor Application Status** regularly
4. **Backup Application Definitions** in Git
5. **Use AppProject** to organize applications
6. **Enable RBAC** for multi-team environments
7. **Configure Alerts** for failed syncs
8. **Test Changes** in dev/staging before production
9. **Document Deployment Procedures** in repository
10. **Regular Audits** of sync history and changes

## 📚 Additional Resources

- [ArgoCD Official Documentation](https://argo-cd.readthedocs.io/)
- [ArgoCD Examples](https://github.com/argoproj/argocd-example-apps)
- [Kubernetes Best Practices](https://kubernetes.io/docs/concepts/configuration/overview/)
- [GitOps Principles](https://www.gitops.tech/)

## 🎓 Quick Reference Commands

```bash
# Application Management
argocd app list                                    # List applications
argocd app get <app-name>                          # Get app details
argocd app sync <app-name>                         # Sync app
argocd app delete <app-name>                       # Delete app

# Repository Management
argocd repo list                                   # List repositories
argocd repo add <repo-url>                         # Add repository
argocd repo rm <repo-url>                          # Remove repository

# Account Management
argocd account list                                # List accounts
argocd account create <username>                   # Create account
argocd account delete <username>                   # Delete account
argocd account update-password                     # Update password

# Cluster Management
argocd cluster list                                # List clusters
argocd cluster add <context-name>                  # Add cluster

# Diagnostics
argocd admin logs                                  # View logs
argocd app logs <app-name>                         # View app logs
argocd app wait <app-name>                         # Wait for sync
argocd app events <app-name>                       # View events
```

---

**Last Updated**: December 22, 2025  
**ArgoCD Version**: 2.8+  
**Status**: ✅ Production Ready
