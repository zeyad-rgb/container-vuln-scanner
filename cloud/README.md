# Cloud Extensions

This directory contains cloud-specific extensions for deploying the Container Vulnerability Scanner on major cloud platforms.

## Supported Platforms

### AWS
- **S3 Storage**: Store scan results and reports
- **EKS**: Deploy on Amazon Elastic Kubernetes Service
- **Lambda**: Serverless scan triggers
- **ECR**: Container image registry

### Azure
- **Blob Storage**: Store scan results and reports
- **AKS**: Deploy on Azure Kubernetes Service
- **Azure Functions**: Serverless scan triggers
- **ACR**: Azure Container Registry

### GCP
- **GCS**: Store scan results and reports
- **GKE**: Deploy on Google Kubernetes Engine
- **Vertex AI**: Advanced ML-based vulnerability analysis
- **GCR/Artifact Registry**: Container image registry

## Quick Start

### AWS
```bash
cd cloud/aws
# Follow instructions in aws/README.md
```

### Azure
```bash
cd cloud/azure
# Follow instructions in azure/README.md
```

### GCP
```bash
cd cloud/gcp
# Follow instructions in gcp/README.md
```

## Architecture Overview

Each cloud platform follows a similar architecture:

```
┌─────────────┐
│  Cloud      │
│  Storage    │◄─── Scan Results & Reports
└─────────────┘
       ▲
       │
┌─────────────┐
│  Kubernetes │◄─── API, Worker, Dashboard
│  Service    │
└─────────────┘
       ▲
       │
┌─────────────┐
│  Serverless │◄─── Trigger Scans
│  Functions  │
└─────────────┘
```

## Integration Points

### Storage Integration
- Replace local database with cloud storage for scan results
- Archive historical scans
- Enable cross-region replication

### Kubernetes Deployment
- Use managed Kubernetes services (EKS/AKS/GKE)
- Auto-scaling based on queue depth
- Load balancing and high availability

### Serverless Functions
- Event-driven scan triggers
- Cost-effective for sporadic usage
- Integration with cloud event systems

## Requirements

### AWS
- AWS CLI configured
- kubectl configured for EKS
- IAM roles with appropriate permissions

### Azure
- Azure CLI installed
- kubectl configured for AKS
- Azure subscription with billing enabled

### GCP
- gcloud CLI installed
- kubectl configured for GKE
- GCP project with billing enabled

## Cost Optimization

- Use spot instances for worker nodes
- Implement auto-scaling policies
- Use lifecycle policies for storage
- Leverage serverless for low-traffic scenarios

## Security Considerations

- Use managed identities/service accounts
- Encrypt data at rest and in transit
- Implement network policies
- Use secrets management (AWS Secrets Manager, Azure Key Vault, GCP Secret Manager)

