# Azure Cloud Extensions

## Features

### 1. Blob Storage for Scan Results
- Store scan results in Azure Blob Storage
- Archive historical scans
- Enable lifecycle management

### 2. AKS Deployment
- Deploy scanner services on Azure Kubernetes Service
- Use Azure Container Registry (ACR)
- Auto-scaling with Azure Monitor

### 3. Azure Functions
- Serverless scan triggers
- Event-driven scanning
- Integration with Azure Event Grid

## Setup Instructions

### Prerequisites
- Azure CLI installed and configured
- kubectl configured for AKS
- Azure subscription

### 1. Blob Storage Configuration

```bash
# Create storage account
az storage account create \
  --name scannersa \
  --resource-group scanner-rg \
  --location eastus \
  --sku Standard_LRS

# Create container
az storage container create \
  --name scan-results \
  --account-name scannersa
```

### 2. AKS Deployment

```bash
# Create AKS cluster
az aks create \
  --resource-group scanner-rg \
  --name scanner-cluster \
  --node-count 2 \
  --enable-addons monitoring

# Get credentials
az aks get-credentials --resource-group scanner-rg --name scanner-cluster

# Deploy application
kubectl apply -f cloud/azure/aks/
```

### 3. Azure Function

```bash
# Create function app
az functionapp create \
  --resource-group scanner-rg \
  --consumption-plan-location eastus \
  --runtime python \
  --runtime-version 3.10 \
  --functions-version 4 \
  --name scanner-function \
  --storage-account scannersa

# Deploy function
cd cloud/azure/function
func azure functionapp publish scanner-function
```

## Architecture

```
┌─────────────┐     ┌──────────┐     ┌─────────┐
│ Blob Storage│◄────│   AKS    │────►│   ACR   │
│             │     │ Services │     │ Images  │
└─────────────┘     └──────────┘     └─────────┘
                           │
                           ▼
                    ┌──────────────┐
                    │   Function   │
                    │     App     │
                    └──────────────┘
```

