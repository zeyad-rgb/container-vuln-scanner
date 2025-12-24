# Azure Cloud Setup Guide

This guide provides detailed instructions for setting up and deploying the Container Vulnerability Scanner on Azure.

## Prerequisites

- Azure Subscription
- Azure CLI installed and configured
- kubectl configured for AKS
- Docker installed locally
- Python 3.10+

## 1. Azure Container Registry (ACR)

### 1.1 Create ACR Instance

```bash
# Create resource group
az group create \
  --name scanner-rg \
  --location eastus

# Create container registry
az acr create \
  --resource-group scanner-rg \
  --name scannerreg \
  --sku Basic \
  --location eastus

# Get registry details
az acr show \
  --resource-group scanner-rg \
  --name scannerreg
```

### 1.2 Push Images to ACR

```bash
# Get ACR login credentials
az acr login --name scannerreg

# Build images
docker build -t container-scanner-api:latest api/
docker build -t container-scanner-worker:latest worker/
docker build -t container-scanner-dashboard:latest dashboard/

# Tag for ACR
docker tag container-scanner-api:latest \
  scannerreg.azurecr.io/container-scanner:api-latest
docker tag container-scanner-worker:latest \
  scannerreg.azurecr.io/container-scanner:worker-latest
docker tag container-scanner-dashboard:latest \
  scannerreg.azurecr.io/container-scanner:dashboard-latest

# Push images
docker push scannerreg.azurecr.io/container-scanner:api-latest
docker push scannerreg.azurecr.io/container-scanner:worker-latest
docker push scannerreg.azurecr.io/container-scanner:dashboard-latest
```

### 1.3 Enable ACR Image Scanning

```bash
# Enable Defender for Container Registries
az security atp storage update \
  --storage-account scanner-storage \
  --resource-group scanner-rg \
  --is-enabled true

# Run manual scan
az acr scan \
  --registry scannerreg \
  --image-name container-scanner:api-latest
```

## 2. Azure SQL Database

### 2.1 Create SQL Server and Database

```bash
# Create SQL server
az sql server create \
  --name scanner-db-server \
  --resource-group scanner-rg \
  --location eastus \
  --admin-user scanner_admin \
  --admin-password YourSecurePassword123!

# Create database
az sql db create \
  --resource-group scanner-rg \
  --server scanner-db-server \
  --name scanner_db \
  --edition Standard \
  --service-objective S0

# Get server FQDN
az sql server show \
  --resource-group scanner-rg \
  --name scanner-db-server \
  --query fullyQualifiedDomainName
```

### 2.2 Configure Firewall Rules

```bash
# Allow Azure services
az sql server firewall-rule create \
  --resource-group scanner-rg \
  --server scanner-db-server \
  --name AllowAzureServices \
  --start-ip-address 0.0.0.0 \
  --end-ip-address 0.0.0.0

# Allow your IP
az sql server firewall-rule create \
  --resource-group scanner-rg \
  --server scanner-db-server \
  --name AllowMyIP \
  --start-ip-address YOUR_IP_ADDRESS \
  --end-ip-address YOUR_IP_ADDRESS
```

### 2.3 Create Database User and Tables

```bash
# Connect to database
sqlcmd -S scanner-db-server.database.windows.net -U scanner_admin -P YourSecurePassword123! -d scanner_db

# Create user
CREATE LOGIN scanner_user WITH PASSWORD = 'ScannerPassword123!';
CREATE USER scanner_user FOR LOGIN scanner_user;

# Create table
CREATE TABLE scan_results (
  id INT PRIMARY KEY IDENTITY(1,1),
  image_name NVARCHAR(255) NOT NULL,
  scan_date DATETIME DEFAULT GETUTCDATE(),
  status NVARCHAR(50),
  total_vulnerabilities INT,
  critical_count INT,
  high_count INT,
  medium_count INT,
  low_count INT,
  raw_result NVARCHAR(MAX)
);

# Grant permissions
GRANT SELECT, INSERT, UPDATE, DELETE ON scan_results TO scanner_user;

# Create indexes
CREATE INDEX idx_image_name ON scan_results(image_name);
CREATE INDEX idx_scan_date ON scan_results(scan_date);
```

### 2.4 Enable Advanced Threat Protection

```bash
# Enable threat detection
az sql db threat-policy update \
  --resource-group scanner-rg \
  --server scanner-db-server \
  --name scanner_db \
  --state Enabled \
  --retention-days 30
```

## 3. Azure Kubernetes Service (AKS)

### 3.1 Create AKS Cluster

```bash
# Create AKS cluster
az aks create \
  --resource-group scanner-rg \
  --name scanner-cluster \
  --node-count 2 \
  --vm-set-type VirtualMachineScaleSets \
  --load-balancer-sku standard \
  --enable-managed-identity \
  --network-plugin azure \
  --attach-acr scannerreg \
  --location eastus

# Get credentials
az aks get-credentials \
  --resource-group scanner-rg \
  --name scanner-cluster

# Verify cluster
kubectl get nodes
```

### 3.2 Configure ACR Access

```bash
# Create service principal for ACR access
az ad sp create-for-rbac \
  --skip-assignment \
  --name scanner-acr-sp

# Get service principal details
APPID=$(az ad sp list --display-name scanner-acr-sp --query [0].appId -o tsv)
PASSWORD=$(az ad sp credential reset --id $APPID --query password -o tsv)

# Attach ACR role
az role assignment create \
  --assignee $APPID \
  --role acrpull \
  --scope /subscriptions/{subscription-id}/resourceGroups/scanner-rg/providers/Microsoft.ContainerRegistry/registries/scannerreg
```

### 3.3 Update Kubernetes Manifests

```yaml
# k8s/api.yaml
spec:
  template:
    spec:
      containers:
      - name: api
        image: scannerreg.azurecr.io/container-scanner:api-latest
        env:
        - name: DATABASE_URL
          value: "mssql+pyodbc://scanner_user:ScannerPassword123!@scanner-db-server.database.windows.net:1433/scanner_db?driver=ODBC+Driver+17+for+SQL+Server"
```

### 3.4 Deploy to AKS

```bash
# Create namespace
kubectl create namespace scanner

# Create image pull secret
kubectl create secret docker-registry acr-secret \
  --docker-server=scannerreg.azurecr.io \
  --docker-username=$APPID \
  --docker-password=$PASSWORD \
  --docker-email=scanner@example.com \
  -n scanner

# Deploy manifests
kubectl apply -f k8s/

# Verify deployment
kubectl get pods -n scanner
kubectl get services -n scanner
```

### 3.5 Configure Ingress

```bash
# Install NGINX Ingress Controller
helm repo add ingress-nginx https://kubernetes.github.io/ingress-nginx
helm install nginx-ingress ingress-nginx/ingress-nginx \
  --namespace ingress-nginx \
  --create-namespace \
  --set controller.service.type=LoadBalancer

# Get Ingress IP
kubectl get service nginx-ingress-ingress-nginx-controller -n ingress-nginx
```

## 4. Environment Configuration

### 4.1 Create .env File

```bash
# Azure Configuration
AZURE_SUBSCRIPTION_ID=your-subscription-id
AZURE_TENANT_ID=your-tenant-id
AZURE_CLIENT_ID=your-client-id
AZURE_CLIENT_SECRET=your-client-secret
AZURE_RESOURCE_GROUP=scanner-rg

# ACR Configuration
AZURE_ACR_LOGIN_SERVER=scannerreg.azurecr.io
AZURE_ACR_REGISTRY_NAME=scannerreg

# SQL Configuration
AZURE_SQL_SERVER=scanner-db-server.database.windows.net
AZURE_SQL_DATABASE=scanner_db
AZURE_SQL_USER=scanner_user
AZURE_SQL_PASSWORD=ScannerPassword123!
AZURE_SQL_PORT=1433

# Application
APP_ENV=production
LOG_LEVEL=INFO
```

### 4.2 Store Secrets in Azure Key Vault

```bash
# Create Key Vault
az keyvault create \
  --resource-group scanner-rg \
  --name scanner-vault \
  --location eastus

# Store secrets
az keyvault secret set \
  --vault-name scanner-vault \
  --name sql-password \
  --value ScannerPassword123!

az keyvault secret set \
  --vault-name scanner-vault \
  --name sql-connection-string \
  --value "mssql+pyodbc://scanner_user:ScannerPassword123!@scanner-db-server.database.windows.net:1433/scanner_db?driver=ODBC+Driver+17+for+SQL+Server"
```

## 5. RBAC and Security

### 5.1 Create Azure AD Service Principal

```bash
# Create service principal
az ad sp create-for-rbac \
  --name scanner-sp \
  --role contributor \
  --scopes /subscriptions/{subscription-id}/resourceGroups/scanner-rg

# Create App Registration
az ad app create \
  --display-name "Container Scanner"

# Get application details
az ad app list --filter "displayName eq 'Container Scanner'" -o table
```

### 5.2 Configure Pod Identity

```bash
# Install Azure AD Pod Identity
helm repo add aad-pod-identity https://raw.githubusercontent.com/Azure/aad-pod-identity/master/charts
helm install aad-pod-identity aad-pod-identity/aad-pod-identity \
  --namespace kube-system

# Create managed identity
az identity create \
  --resource-group scanner-rg \
  --name scanner-identity

# Assign role to identity
az role assignment create \
  --role reader \
  --assignee scanner-identity-principal-id \
  --scope /subscriptions/{subscription-id}/resourceGroups/scanner-rg
```

## 6. Monitoring and Logging

### 6.1 Azure Monitor

```bash
# Create Application Insights
az monitor app-insights component create \
  --app scanner-insights \
  --location eastus \
  --resource-group scanner-rg \
  --application-type web

# Get instrumentation key
az monitor app-insights component show \
  --app scanner-insights \
  --resource-group scanner-rg \
  --query instrumentationKey
```

### 6.2 Azure Log Analytics

```bash
# Create Log Analytics Workspace
az monitor log-analytics workspace create \
  --resource-group scanner-rg \
  --workspace-name scanner-logs

# Enable container monitoring on AKS
az aks enable-addons \
  --resource-group scanner-rg \
  --name scanner-cluster \
  --addons monitoring

# Get workspace ID
az monitor log-analytics workspace show \
  --resource-group scanner-rg \
  --workspace-name scanner-logs \
  --query customerId
```

### 6.3 Configure Alerts

```bash
# Create metric alert for high vulnerabilities
az monitor metrics alert create \
  --resource-group scanner-rg \
  --name high-vulnerabilities-alert \
  --scopes /subscriptions/{subscription-id}/resourceGroups/scanner-rg/providers/Microsoft.Insights/components/scanner-insights \
  --condition "avg TotalVulnerabilities > 50" \
  --window-size 5m \
  --evaluation-frequency 1m \
  --action create_action_group scanner-action-group
```

## 7. Backup and Recovery

### 7.1 Database Backups

```bash
# Create backup
az sql db copy \
  --resource-group scanner-rg \
  --server scanner-db-server \
  --name scanner_db \
  --dest-server scanner-db-server \
  --dest-name scanner_db_backup

# List backups
az sql db list-backups \
  --resource-group scanner-rg \
  --server scanner-db-server \
  --name scanner_db

# Restore from backup
az sql db restore \
  --resource-group scanner-rg \
  --server scanner-db-server \
  --name scanner_db_restored \
  --backup-resource-id /subscriptions/{subscription-id}/resourceGroups/scanner-rg/providers/Microsoft.Sql/servers/scanner-db-server/databases/scanner_db/backups/...
```

### 7.2 Enable Geo-Replication

```bash
# Create secondary database
az sql db replica create \
  --resource-group scanner-rg \
  --server scanner-db-server \
  --name scanner_db \
  --partner-server scanner-db-server-secondary \
  --partner-resource-group scanner-rg-secondary
```

## 8. Cost Optimization

### 8.1 Auto-scaling

```bash
# Configure autoscale settings
az aks update \
  --resource-group scanner-rg \
  --name scanner-cluster \
  --enable-cluster-autoscaling \
  --min-count 1 \
  --max-count 10
```

### 8.2 Reserved Instances

```bash
# Check pricing
az vm pricing list \
  --resource-group scanner-rg

# Purchase reserved instances
az reservations purchase \
  --sku Standard_D2s_v3 \
  --term P1Y \
  --billing-plan Upfront
```

## 9. Testing the Setup

```bash
# Test ACR connectivity
az acr repository list --name scannerreg

# Test SQL connectivity
sqlcmd -S scanner-db-server.database.windows.net -U scanner_user -P ScannerPassword123! -d scanner_db -Q "SELECT COUNT(*) FROM scan_results"

# Test AKS deployment
kubectl get all -n scanner

# Test application
kubectl port-forward -n scanner svc/api 8000:8000 &
curl http://localhost:8000/health
```

## 10. Cleanup

```bash
# Delete resource group (deletes all resources)
az group delete \
  --resource-group scanner-rg \
  --yes --no-wait
```

## Troubleshooting

### ACR Login Fails
```bash
az acr login --name scannerreg
az acr credential show --name scannerreg
```

### AKS Pod Cannot Pull Image
```bash
kubectl describe pod <pod-name> -n scanner
kubectl logs <pod-name> -n scanner
```

### SQL Connection Issues
```bash
# Check firewall rules
az sql server firewall-rule list --resource-group scanner-rg --server scanner-db-server

# Test connection
sqlcmd -S scanner-db-server.database.windows.net -U scanner_admin -P YourSecurePassword123!
```

## References

- [Azure Container Registry Documentation](https://docs.microsoft.com/en-us/azure/container-registry/)
- [Azure SQL Database Documentation](https://docs.microsoft.com/en-us/azure/azure-sql/)
- [Azure Kubernetes Service Documentation](https://docs.microsoft.com/en-us/azure/aks/)
- [Azure CLI Documentation](https://docs.microsoft.com/en-us/cli/azure/)
