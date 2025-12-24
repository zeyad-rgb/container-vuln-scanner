# Cloud Extensions Implementation Guide

This document outlines the bonus cloud extension features for the Container Vulnerability Scanner, covering AWS, Azure, and GCP integrations.

## Overview

The scanner can be extended to integrate with cloud-native container registries and databases from major cloud providers. This enables organizations to:
- Scan container images directly from cloud registries
- Deploy on managed Kubernetes services
- Store results in managed databases
- Leverage cloud-specific features for scalability and security

## AWS Integration

### Features

1. **Amazon ECR Scanning**
   - Scan container images directly from ECR
   - Automatic scanning on image push (optional)
   - Integration with ECR lifecycle policies

2. **Amazon EKS Deployment**
   - Deploy scanner on managed Kubernetes
   - Auto-scaling capabilities
   - IAM role-based access control
   - CloudWatch integration for logging

3. **Amazon RDS Storage**
   - Store scan results in RDS PostgreSQL or MySQL
   - Automated backups and snapshots
   - Multi-AZ for high availability
   - Encryption at rest and in transit

### Implementation Files

- **Cloud Directory:** `cloud/aws/`
- **Files to Create:**
  - `ecr-scanner.py` - ECR integration module
  - `rds-connection.py` - RDS database connector
  - `eks/deployment.yaml` - EKS manifest
  - `eks/service.yaml` - Service configuration
  - `iam-policy.json` - IAM permissions
  - `requirements.txt` - AWS SDK dependencies

### Key Modules

```python
# ecr_scanner.py - ECR image scanning
class ECRScanner:
    def __init__(self, region, registry_id):
        self.ecr_client = boto3.client('ecr', region_name=region)
        self.registry_id = registry_id
    
    def get_images(self):
        """Retrieve all images from ECR"""
    
    def trigger_scan(self, repository, image_tag):
        """Trigger vulnerability scan"""
    
    def get_scan_results(self, repository, image_tag):
        """Retrieve scan results"""
```

---

## Azure Integration

### Features

1. **Azure Container Registry (ACR) Scanning**
   - Scan container images from ACR
   - Integration with ACR image scanning
   - Webhook support for automated scanning

2. **Azure Kubernetes Service (AKS) Deployment**
   - Deploy scanner on managed AKS cluster
   - Azure Policy for compliance
   - Azure Monitor integration
   - RBAC and managed identity support

3. **Azure SQL Database Storage**
   - Store scan results in Azure SQL
   - Automatic backups and geo-replication
   - Azure Advanced Threat Protection
   - Managed database security

### Implementation Files

- **Cloud Directory:** `cloud/azure/`
- **Files to Create:**
  - `acr-scanner.py` - ACR integration module
  - `sql-connection.py` - Azure SQL connector
  - `aks/deployment.yaml` - AKS manifest
  - `aks/service.yaml` - Service configuration
  - `rbac.yaml` - Role-based access control
  - `requirements.txt` - Azure SDK dependencies

### Key Modules

```python
# acr_scanner.py - ACR image scanning
class ACRScanner:
    def __init__(self, registry_url, credential):
        self.registry_url = registry_url
        self.acr_client = ContainerRegistryClient(registry_url, credential)
    
    def list_repositories(self):
        """List all repositories in ACR"""
    
    def trigger_scan(self, repository, image_tag):
        """Trigger image scan in ACR"""
    
    def get_scan_results(self, repository, image_tag):
        """Retrieve scan results"""
```

---

## GCP Integration

### Features

1. **Google Artifact Registry Scanning**
   - Scan container images from Artifact Registry
   - Automatic image analysis
   - CVE detection and reporting

2. **Google Kubernetes Engine (GKE) Deployment**
   - Deploy scanner on managed GKE cluster
   - Google Cloud Operations Suite integration
   - Binary Authorization support
   - Workload Identity for secure authentication

3. **Cloud SQL Storage**
   - Store scan results in Cloud SQL
   - Automatic backups and Point-in-Time Recovery
   - Private IP support
   - Cloud SQL Auth for secure access

### Implementation Files

- **Cloud Directory:** `cloud/gcp/`
- **Files to Create:**
  - `artifact-registry-scanner.py` - Artifact Registry integration
  - `cloud-sql-connection.py` - Cloud SQL connector
  - `gke/deployment.yaml` - GKE manifest
  - `gke/service.yaml` - Service configuration
  - `workload-identity.yaml` - Workload identity setup
  - `requirements.txt` - GCP SDK dependencies

### Key Modules

```python
# artifact_registry_scanner.py - Artifact Registry scanning
class ArtifactRegistryScanner:
    def __init__(self, project_id, region, repository):
        self.project_id = project_id
        self.region = region
        self.repository = repository
        self.client = artifactregistry_v1.ArtifactRegistryClient()
    
    def list_images(self):
        """List all images in repository"""
    
    def analyze_image(self, image_name, image_tag):
        """Trigger image analysis"""
    
    def get_vulnerabilities(self, image_name, image_tag):
        """Retrieve vulnerability results"""
```

---

## Implementation Roadmap

### Phase 1: AWS Integration (Foundation)
1. [ ] Set up AWS SDK and authentication
2. [ ] Implement ECR scanner module
3. [ ] Implement RDS connection
4. [ ] Create EKS manifests
5. [ ] Add IAM policies
6. [ ] Test ECR → Trivy → RDS workflow

### Phase 2: Azure Integration
1. [ ] Set up Azure SDK and authentication
2. [ ] Implement ACR scanner module
3. [ ] Implement Azure SQL connection
4. [ ] Create AKS manifests
5. [ ] Add RBAC configuration
6. [ ] Test ACR → Trivy → SQL workflow

### Phase 3: GCP Integration
1. [ ] Set up GCP SDK and authentication
2. [ ] Implement Artifact Registry scanner
3. [ ] Implement Cloud SQL connection
4. [ ] Create GKE manifests
5. [ ] Add Workload Identity setup
6. [ ] Test Artifact Registry → Trivy → SQL workflow

### Phase 4: Testing & Documentation
1. [ ] Integration tests for each cloud provider
2. [ ] Update README with cloud setup guides
3. [ ] Create terraform templates (optional)
4. [ ] Performance benchmarking
5. [ ] Cost analysis per provider

---

## Common Architecture Patterns

### Multi-Cloud Adapter Pattern

```
┌──────────────────────────────────────────────────────┐
│         Cloud Registry Adapter Interface             │
└──────────────────────────────────────────────────────┘
         │              │              │
         ▼              ▼              ▼
    ┌────────┐     ┌────────┐     ┌────────┐
    │  ECR   │     │  ACR   │     │ Artifact
    │Adapter │     │Adapter │     │Registry│
    │        │     │        │     │Adapter │
    └────────┘     └────────┘     └────────┘
         │              │              │
         └──────────────┼──────────────┘
                        ▼
              ┌──────────────────┐
              │ Trivy Scanner    │
              └──────────────────┘
                        │
         ┌──────────────┼──────────────┐
         ▼              ▼              ▼
    ┌────────┐     ┌────────┐     ┌────────┐
    │  RDS   │     │ Azure  │     │ Cloud  │
    │   SQL  │     │  SQL   │     │  SQL   │
    └────────┘     └────────┘     └────────┘
```

### Configuration Structure

```yaml
# config/cloud-config.yaml
cloud_providers:
  aws:
    enabled: true
    region: us-east-1
    ecr:
      registry_id: "123456789"
    rds:
      endpoint: "scanner-db.xxxxx.rds.amazonaws.com"
      database: "scanner_db"
  
  azure:
    enabled: true
    resource_group: "scanner-rg"
    acr:
      login_server: "scannerreg.azurecr.io"
    sql:
      server: "scanner-db-server.database.windows.net"
      database: "scanner_db"
  
  gcp:
    enabled: true
    project_id: "my-project-123"
    artifact_registry:
      region: "us-central1"
    cloud_sql:
      instance: "my-project-123:us-central1:scanner-db"
```

---

## Environment Variables Reference

### AWS
```bash
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=***
AWS_SECRET_ACCESS_KEY=***
AWS_ECR_REGISTRY_ID=123456789
AWS_RDS_ENDPOINT=scanner-db.xxxxx.rds.amazonaws.com
AWS_RDS_DATABASE=scanner_db
AWS_RDS_USER=scanner_user
AWS_RDS_PASSWORD=***
```

### Azure
```bash
AZURE_SUBSCRIPTION_ID=***
AZURE_TENANT_ID=***
AZURE_CLIENT_ID=***
AZURE_CLIENT_SECRET=***
AZURE_RESOURCE_GROUP=scanner-rg
AZURE_ACR_LOGIN_SERVER=scannerreg.azurecr.io
AZURE_SQL_SERVER=scanner-db-server.database.windows.net
AZURE_SQL_DATABASE=scanner_db
AZURE_SQL_USER=scanner_user
AZURE_SQL_PASSWORD=***
```

### GCP
```bash
GOOGLE_CLOUD_PROJECT=my-project-123
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json
GCP_ARTIFACT_REGISTRY_REGION=us-central1
GCP_ARTIFACT_REGISTRY_REPO=container-scanner
GCP_CLOUD_SQL_INSTANCE=my-project-123:us-central1:scanner-db
GCP_CLOUD_SQL_DATABASE=scanner_db
GCP_CLOUD_SQL_USER=scanner_user
GCP_CLOUD_SQL_PASSWORD=***
```

---

## Testing Checklist

- [ ] AWS ECR can be queried for images
- [ ] AWS RDS connection works and tables are created
- [ ] Scan results are stored in RDS
- [ ] EKS deployment completes successfully
- [ ] Azure ACR can be queried for images
- [ ] Azure SQL connection works and tables are created
- [ ] Scan results are stored in Azure SQL
- [ ] AKS deployment completes successfully
- [ ] GCP Artifact Registry can be queried for images
- [ ] Cloud SQL connection works and tables are created
- [ ] Scan results are stored in Cloud SQL
- [ ] GKE deployment completes successfully
- [ ] Multi-cloud scanning works in sequence
- [ ] Proper error handling for cloud API failures
- [ ] Logging captures cloud provider operations

---

## Security Considerations

### Authentication & Authorization
- Use IAM roles instead of access keys where possible (AWS/GCP)
- Implement Azure Managed Identities for AKS
- Store credentials in secure vaults (AWS Secrets Manager, Azure Key Vault, GCP Secret Manager)
- Implement least-privilege access policies

### Encryption
- Enable encryption in transit (TLS/SSL)
- Enable encryption at rest for databases
- Use cloud provider KMS for key management
- Encrypt sensitive data in scan results

### Network Security
- Use private endpoints for database connections
- Implement network policies in Kubernetes
- Use VPC peering or private connectivity
- Restrict registry access to specific IPs/ranges

### Compliance
- Enable audit logging for all cloud operations
- Implement data retention policies
- Ensure GDPR/HIPAA compliance as needed
- Regular security assessments

---

## Documentation Files Required

- [ ] `cloud/aws/README.md` - AWS setup and deployment guide
- [ ] `cloud/azure/README.md` - Azure setup and deployment guide
- [ ] `cloud/gcp/README.md` - GCP setup and deployment guide
- [ ] `CLOUD_SETUP.md` - Quick start for cloud deployments
- [ ] Terraform modules (optional) for infrastructure as code

---

## Estimated Implementation Effort

| Component | Effort | Priority |
|-----------|--------|----------|
| AWS ECR Integration | 3-5 days | High |
| AWS RDS Integration | 2-3 days | High |
| AWS EKS Manifests | 2-3 days | High |
| Azure ACR Integration | 3-5 days | High |
| Azure SQL Integration | 2-3 days | High |
| Azure AKS Manifests | 2-3 days | High |
| GCP Artifact Registry | 3-5 days | High |
| GCP Cloud SQL Integration | 2-3 days | High |
| GCP GKE Manifests | 2-3 days | High |
| Testing & Documentation | 3-4 days | High |
| **Total** | **27-39 days** | - |

---

## Additional Resources

### AWS
- [AWS SDK for Python](https://boto3.amazonaws.com/v1/documentation/api/latest/index.html)
- [ECR API Reference](https://docs.aws.amazon.com/AmazonECR/latest/APIReference/)
- [EKS Best Practices](https://aws.github.io/aws-eks-best-practices/)

### Azure
- [Azure SDK for Python](https://github.com/Azure/azure-sdk-for-python)
- [ACR Documentation](https://docs.microsoft.com/en-us/azure/container-registry/)
- [AKS Best Practices](https://docs.microsoft.com/en-us/azure/aks/best-practices)

### GCP
- [Google Cloud Client Libraries](https://cloud.google.com/docs/client-libraries)
- [Artifact Registry Documentation](https://cloud.google.com/artifact-registry/docs)
- [GKE Best Practices](https://cloud.google.com/kubernetes-engine/docs/best-practices)
