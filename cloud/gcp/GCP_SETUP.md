# GCP Cloud Setup Guide

This guide provides detailed instructions for setting up and deploying the Container Vulnerability Scanner on Google Cloud Platform.

## Prerequisites

- Google Cloud Project with billing enabled
- gcloud CLI installed and configured
- kubectl configured for GKE
- Docker installed locally
- Python 3.10+

## 1. Google Artifact Registry

### 1.1 Create Artifact Registry Repository

```bash
# Set project ID
export PROJECT_ID=your-gcp-project
gcloud config set project $PROJECT_ID

# Create repository
gcloud artifacts repositories create container-scanner \
  --repository-format=docker \
  --location=us-central1 \
  --description="Container Vulnerability Scanner"

# List repositories
gcloud artifacts repositories list
```

### 1.2 Push Images to Artifact Registry

```bash
# Configure Docker authentication
gcloud auth configure-docker us-central1-docker.pkg.dev

# Build images
docker build -t container-scanner-api:latest api/
docker build -t container-scanner-worker:latest worker/
docker build -t container-scanner-dashboard:latest dashboard/

# Tag for Artifact Registry
docker tag container-scanner-api:latest \
  us-central1-docker.pkg.dev/$PROJECT_ID/container-scanner/api:latest
docker tag container-scanner-worker:latest \
  us-central1-docker.pkg.dev/$PROJECT_ID/container-scanner/worker:latest
docker tag container-scanner-dashboard:latest \
  us-central1-docker.pkg.dev/$PROJECT_ID/container-scanner/dashboard:latest

# Push images
docker push us-central1-docker.pkg.dev/$PROJECT_ID/container-scanner/api:latest
docker push us-central1-docker.pkg.dev/$PROJECT_ID/container-scanner/worker:latest
docker push us-central1-docker.pkg.dev/$PROJECT_ID/container-scanner/dashboard:latest
```

### 1.3 Enable Image Scanning

```bash
# Enable Binary Authorization API
gcloud services enable binaryauthorization.googleapis.com

# Enable Container Analysis API
gcloud services enable containeranalysis.googleapis.com

# Create vulnerability scanning policy
gcloud beta container images scan <image-url>

# List vulnerability results
gcloud container images list-tags us-central1-docker.pkg.dev/$PROJECT_ID/container-scanner/api
```

## 2. Google Cloud SQL

### 2.1 Create Cloud SQL Instance

```bash
# Enable Cloud SQL Admin API
gcloud services enable sqladmin.googleapis.com

# Create PostgreSQL instance
gcloud sql instances create scanner-db \
  --database-version=POSTGRES_14 \
  --tier=db-f1-micro \
  --region=us-central1 \
  --backup-start-time=03:00 \
  --enable-bin-log \
  --database-flags=cloudsql_iam_authentication=on

# Create MySQL instance (alternative)
gcloud sql instances create scanner-db \
  --database-version=MYSQL_8_0 \
  --tier=db-f1-micro \
  --region=us-central1 \
  --backup-start-time=03:00

# Get instance IP
gcloud sql instances describe scanner-db --format='get(ipAddresses[0].ipAddress)'
```

### 2.2 Create Database and User

```bash
# Create database
gcloud sql databases create scanner_db \
  --instance=scanner-db

# Create user (PostgreSQL)
gcloud sql users create scanner_user \
  --instance=scanner-db \
  --password=ScannerPassword123!

# Grant privileges
gcloud sql databases patch scanner_db \
  --instance=scanner-db
```

### 2.3 Create Tables

```bash
# Connect to Cloud SQL using Cloud SQL Proxy
cloud-sql-proxy $PROJECT_ID:us-central1:scanner-db &

# Connect via psql
PGPASSWORD=ScannerPassword123! psql -h 127.0.0.1 \
  -U scanner_user -d scanner_db

# Create scan_results table
CREATE TABLE scan_results (
  id SERIAL PRIMARY KEY,
  image_name VARCHAR(255) NOT NULL,
  scan_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  status VARCHAR(50),
  total_vulnerabilities INTEGER,
  critical_count INTEGER,
  high_count INTEGER,
  medium_count INTEGER,
  low_count INTEGER,
  raw_result TEXT
);

# Create indexes
CREATE INDEX idx_image_name ON scan_results(image_name);
CREATE INDEX idx_scan_date ON scan_results(scan_date);
CREATE INDEX idx_status ON scan_results(status);
```

### 2.4 Configure Connection

```bash
# Create Cloud SQL connection name
gcloud sql instances describe scanner-db --format='get(connectionName)'

# Example: your-project:us-central1:scanner-db
```

## 3. Google Kubernetes Engine (GKE)

### 3.1 Create GKE Cluster

```bash
# Enable GKE API
gcloud services enable container.googleapis.com

# Create cluster
gcloud container clusters create scanner-cluster \
  --region=us-central1 \
  --num-nodes=2 \
  --machine-type=n1-standard-2 \
  --enable-autoscaling \
  --min-nodes=1 \
  --max-nodes=5 \
  --enable-autorepair \
  --enable-autoupgrade \
  --enable-stackdriver-kubernetes \
  --addons=HorizontalPodAutoscaling,HttpLoadBalancing \
  --workload-pool=$PROJECT_ID.svc.id.goog

# Get credentials
gcloud container clusters get-credentials scanner-cluster --region=us-central1

# Verify cluster
kubectl get nodes
```

### 3.2 Configure Workload Identity

```bash
# Create Kubernetes service account
kubectl create namespace scanner
kubectl create serviceaccount scanner-sa -n scanner

# Create Google Service Account
gcloud iam service-accounts create scanner-gsa \
  --display-name="Scanner Service Account"

# Bind Kubernetes SA to Google SA
gcloud iam service-accounts add-iam-policy-binding \
  scanner-gsa@$PROJECT_ID.iam.gserviceaccount.com \
  --role roles/iam.workloadIdentityUser \
  --member "serviceAccount:$PROJECT_ID.svc.id.goog[scanner/scanner-sa]"

# Annotate Kubernetes SA
kubectl annotate serviceaccount scanner-sa \
  -n scanner \
  iam.gke.io/gcp-service-account=scanner-gsa@$PROJECT_ID.iam.gserviceaccount.com
```

### 3.3 Grant Service Account Permissions

```bash
# Grant Cloud SQL connection permission
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member=serviceAccount:scanner-gsa@$PROJECT_ID.iam.gserviceaccount.com \
  --role=roles/cloudsql.client

# Grant Artifact Registry permission
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member=serviceAccount:scanner-gsa@$PROJECT_ID.iam.gserviceaccount.com \
  --role=roles/artifactregistry.reader

# Grant logging permission
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member=serviceAccount:scanner-gsa@$PROJECT_ID.iam.gserviceaccount.com \
  --role=roles/logging.logWriter
```

### 3.4 Update Kubernetes Manifests

```yaml
# k8s/api.yaml
spec:
  template:
    metadata:
      annotations:
        iam.gke.io/gcp-service-account: scanner-gsa@PROJECT_ID.iam.gserviceaccount.com
    spec:
      serviceAccountName: scanner-sa
      containers:
      - name: api
        image: us-central1-docker.pkg.dev/PROJECT_ID/container-scanner/api:latest
        env:
        - name: CLOUD_SQL_CONNECTION_NAME
          value: "PROJECT_ID:us-central1:scanner-db"
        - name: DB_USER
          value: "scanner_user"
        - name: DB_PASSWORD
          valueFrom:
            secretKeyRef:
              name: scanner-secrets
              key: db-password
        - name: DB_NAME
          value: "scanner_db"
```

### 3.5 Deploy to GKE

```bash
# Create secret
kubectl create secret generic scanner-secrets \
  --from-literal=db-password=ScannerPassword123! \
  -n scanner

# Deploy manifests
kubectl apply -f k8s/

# Verify deployment
kubectl get pods -n scanner
kubectl get services -n scanner
```

### 3.6 Configure Load Balancer

```bash
# Create NetworkLoadBalancer service
kubectl apply -f - <<EOF
apiVersion: v1
kind: Service
metadata:
  name: scanner-lb
  namespace: scanner
spec:
  type: LoadBalancer
  ports:
  - port: 80
    targetPort: 8000
    protocol: TCP
  selector:
    app: api
EOF

# Get load balancer IP
kubectl get svc scanner-lb -n scanner
```

## 4. Environment Configuration

### 4.1 Create .env File

```bash
# GCP Configuration
GOOGLE_CLOUD_PROJECT=your-gcp-project
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account-key.json

# Artifact Registry
GCP_ARTIFACT_REGISTRY_REGION=us-central1
GCP_ARTIFACT_REGISTRY_REPO=container-scanner

# Cloud SQL
GCP_CLOUD_SQL_INSTANCE=your-project:us-central1:scanner-db
GCP_CLOUD_SQL_DATABASE=scanner_db
GCP_CLOUD_SQL_USER=scanner_user
GCP_CLOUD_SQL_PASSWORD=ScannerPassword123!

# Application
APP_ENV=production
LOG_LEVEL=INFO
```

### 4.2 Create Service Account Key

```bash
# Create key
gcloud iam service-accounts keys create scanner-sa-key.json \
  --iam-account=scanner-gsa@$PROJECT_ID.iam.gserviceaccount.com

# Set environment variable
export GOOGLE_APPLICATION_CREDENTIALS=$(pwd)/scanner-sa-key.json
```

### 4.3 Store Secrets in Secret Manager

```bash
# Create secrets
echo -n "ScannerPassword123!" | gcloud secrets create scanner-db-password --data-file=-

echo -n "postgresql://scanner_user:ScannerPassword123!@/scanner_db?host=/cloudsql/$PROJECT_ID:us-central1:scanner-db" | \
  gcloud secrets create scanner-db-url --data-file=-

# Grant access to service account
gcloud secrets add-iam-policy-binding scanner-db-password \
  --member=serviceAccount:scanner-gsa@$PROJECT_ID.iam.gserviceaccount.com \
  --role=roles/secretmanager.secretAccessor

gcloud secrets add-iam-policy-binding scanner-db-url \
  --member=serviceAccount:scanner-gsa@$PROJECT_ID.iam.gserviceaccount.com \
  --role=roles/secretmanager.secretAccessor
```

## 5. IAM and Security

### 5.1 Create Custom IAM Role

```bash
# Define role
gcloud iam roles create scannerAdmin \
  --project=$PROJECT_ID \
  --title="Scanner Admin" \
  --description="Custom role for scanner administration" \
  --permissions=cloudsql.instances.get,cloudsql.instances.list,artifactregistry.repositories.list

# Assign role
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member=serviceAccount:scanner-gsa@$PROJECT_ID.iam.gserviceaccount.com \
  --role=projects/$PROJECT_ID/roles/scannerAdmin
```

### 5.2 Enable Binary Authorization

```bash
# Enable service
gcloud services enable binaryauthorization.googleapis.com

# Get attestor public key
gcloud beta container binauthz attestors list

# Require attestation for deployments
gcloud container binauthz policy import policy.yaml
```

## 6. Monitoring and Logging

### 6.1 Cloud Logging

```bash
# Enable Cloud Logging API
gcloud services enable logging.googleapis.com

# View logs
gcloud logging read "resource.type=k8s_container" --limit 50

# Create log sink
gcloud logging sinks create scanner-sink \
  gs://scanner-logs \
  --log-filter='resource.type=k8s_container'
```

### 6.2 Cloud Monitoring

```bash
# Enable Cloud Monitoring API
gcloud services enable monitoring.googleapis.com

# Create alert policy
gcloud alpha monitoring policies create \
  --notification-channels=CHANNEL_ID \
  --display-name="Scanner Vulnerabilities Alert" \
  --condition-display-name="High Vulnerabilities"
```

### 6.3 Create Dashboard

```bash
# List existing dashboards
gcloud monitoring dashboards list

# Create custom dashboard
gcloud monitoring dashboards create --config-from-file=dashboard.yaml
```

## 7. Backup and Recovery

### 7.1 Cloud SQL Backups

```bash
# Enable automated backups
gcloud sql backups describe --instance=scanner-db

# Create manual backup
gcloud sql backups create \
  --instance=scanner-db \
  --description="Manual backup"

# List backups
gcloud sql backups list --instance=scanner-db

# Restore from backup
gcloud sql backups restore BACKUP_ID \
  --backup-instance=scanner-db
```

### 7.2 Enable Point-in-Time Recovery

```bash
# Check retention
gcloud sql instances describe scanner-db \
  --format='get(settings.backupConfiguration.backupRetentionSettings.retentionUnit)'

# Perform point-in-time recovery
gcloud sql backups restore \
  --backup-instance=scanner-db \
  --point-in-time=2024-01-15T12:00:00Z
```

## 8. Cost Optimization

### 8.1 Auto-scaling Configuration

```bash
# Update cluster autoscaling
gcloud container clusters update scanner-cluster \
  --region=us-central1 \
  --enable-autoscaling \
  --min-nodes=1 \
  --max-nodes=10

# Set pod autoscaling
kubectl autoscale deployment api \
  --min=1 --max=5 \
  -n scanner
```

### 8.2 Committed Use Discounts

```bash
# List CUD recommendations
gcloud compute instances list

# Purchase CUD
gcloud compute commitments create scanner-cud \
  --plan=one-year \
  --resources=MACHINE_TYPE \
  --region=us-central1
```

## 9. Testing the Setup

```bash
# Test Artifact Registry
gcloud artifacts repositories list

# Test Cloud SQL connection
gcloud sql connect scanner-db \
  --user=scanner_user

# Test GKE cluster
kubectl get nodes

# Test application
kubectl port-forward -n scanner svc/api 8000:8000 &
curl http://localhost:8000/health
```

## 10. Cleanup

```bash
# Delete GKE cluster
gcloud container clusters delete scanner-cluster --region=us-central1

# Delete Cloud SQL instance
gcloud sql instances delete scanner-db

# Delete Artifact Registry
gcloud artifacts repositories delete container-scanner --location=us-central1

# Delete service accounts
gcloud iam service-accounts delete scanner-gsa@$PROJECT_ID.iam.gserviceaccount.com
```

## Troubleshooting

### Artifact Registry Push Fails
```bash
# Re-authenticate Docker
gcloud auth configure-docker us-central1-docker.pkg.dev

# Check permissions
gcloud projects get-iam-policy $PROJECT_ID --flatten="bindings[].members" --filter="bindings.members:*"
```

### Cloud SQL Connection Issues
```bash
# Test connection
cloud-sql-proxy $PROJECT_ID:us-central1:scanner-db

# Check instance status
gcloud sql instances describe scanner-db

# View instance logs
gcloud sql operations list --instance=scanner-db
```

### GKE Pod Cannot Pull Image
```bash
# Check pod events
kubectl describe pod <pod-name> -n scanner

# Check service account
kubectl get serviceaccount scanner-sa -n scanner -o yaml

# Check workload identity binding
gcloud iam service-accounts get-iam-policy \
  scanner-gsa@$PROJECT_ID.iam.gserviceaccount.com
```

## References

- [Google Artifact Registry Documentation](https://cloud.google.com/artifact-registry/docs)
- [Google Cloud SQL Documentation](https://cloud.google.com/sql/docs)
- [Google Kubernetes Engine Documentation](https://cloud.google.com/kubernetes-engine/docs)
- [gcloud CLI Documentation](https://cloud.google.com/sdk/gcloud/reference)
- [Workload Identity Documentation](https://cloud.google.com/kubernetes-engine/docs/how-to/workload-identity)
