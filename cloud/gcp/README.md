# GCP Cloud Extensions

## Features

### 1. GCS Storage for Scan Results
- Store scan results in Google Cloud Storage
- Archive historical scans
- Enable lifecycle policies

### 2. GKE Deployment
- Deploy scanner services on Google Kubernetes Engine
- Use Google Container Registry (GCR) or Artifact Registry
- Auto-scaling with Cloud Monitoring

### 3. Vertex AI Integration
- Use Vertex AI for advanced vulnerability analysis
- ML-based risk scoring
- Automated remediation suggestions

## Setup Instructions

### Prerequisites
- gcloud CLI installed and configured
- kubectl configured for GKE
- GCP project with billing enabled

### 1. GCS Configuration

```bash
# Create bucket
gsutil mb -p PROJECT_ID -l us-central1 gs://container-scanner-results

# Set lifecycle policy
gsutil lifecycle set cloud/gcp/lifecycle.json gs://container-scanner-results
```

### 2. GKE Deployment

```bash
# Create GKE cluster
gcloud container clusters create scanner-cluster \
  --num-nodes=2 \
  --zone=us-central1-a \
  --enable-autoscaling \
  --min-nodes=1 \
  --max-nodes=5

# Get credentials
gcloud container clusters get-credentials scanner-cluster --zone us-central1-a

# Deploy application
kubectl apply -f cloud/gcp/gke/
```

### 3. Vertex AI Integration

```bash
# Enable Vertex AI API
gcloud services enable aiplatform.googleapis.com

# Create Vertex AI endpoint
python cloud/gcp/vertex_ai/setup.py
```

## Architecture

```
┌─────────┐     ┌──────────┐     ┌─────────┐
│   GCS   │◄────│   GKE    │────►│   GCR   │
│ Storage │     │ Services │     │ Images  │
└─────────┘     └──────────┘     └─────────┘
                       │
                       ▼
                 ┌──────────┐
                 │ Vertex AI│
                 │ Analysis │
                 └──────────┘
```

