# AWS Cloud Setup Guide

This guide provides detailed instructions for setting up and deploying the Container Vulnerability Scanner on AWS.

## Prerequisites

- AWS Account with appropriate permissions
- AWS CLI installed and configured
- kubectl configured for EKS
- Docker installed locally
- Python 3.10+

## 1. Amazon ECR (Elastic Container Registry)

### 1.1 Create an ECR Repository

```bash
# Create repository for container images
aws ecr create-repository \
  --repository-name container-scanner \
  --region us-east-1

# Get repository details
aws ecr describe-repositories \
  --repository-names container-scanner \
  --region us-east-1
```

### 1.2 Push Images to ECR

```bash
# Get login credentials
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin \
  123456789012.dkr.ecr.us-east-1.amazonaws.com

# Build and tag images
docker build -t container-scanner-api:latest api/
docker build -t container-scanner-worker:latest worker/
docker build -t container-scanner-dashboard:latest dashboard/

# Tag for ECR
docker tag container-scanner-api:latest \
  123456789012.dkr.ecr.us-east-1.amazonaws.com/container-scanner:api-latest
docker tag container-scanner-worker:latest \
  123456789012.dkr.ecr.us-east-1.amazonaws.com/container-scanner:worker-latest
docker tag container-scanner-dashboard:latest \
  123456789012.dkr.ecr.us-east-1.amazonaws.com/container-scanner:dashboard-latest

# Push images
docker push 123456789012.dkr.ecr.us-east-1.amazonaws.com/container-scanner:api-latest
docker push 123456789012.dkr.ecr.us-east-1.amazonaws.com/container-scanner:worker-latest
docker push 123456789012.dkr.ecr.us-east-1.amazonaws.com/container-scanner:dashboard-latest
```

### 1.3 Scan ECR Images

```bash
# Enable ECR image scanning
aws ecr put-image-scanning-configuration \
  --repository-name container-scanner \
  --image-scanning-configuration scanOnPush=true \
  --region us-east-1

# Manually scan image
aws ecr start-image-scan \
  --repository-name container-scanner \
  --image-id imageTag=api-latest \
  --region us-east-1

# Get scan results
aws ecr describe-image-scan-findings \
  --repository-name container-scanner \
  --image-id imageTag=api-latest \
  --region us-east-1
```

## 2. Amazon RDS (Relational Database Service)

### 2.1 Create RDS Instance

```bash
# Create DB subnet group
aws rds create-db-subnet-group \
  --db-subnet-group-name scanner-subnet-group \
  --db-subnet-group-description "Scanner database subnet" \
  --subnet-ids subnet-xxxxxxxx subnet-xxxxxxxx \
  --region us-east-1

# Create RDS PostgreSQL instance
aws rds create-db-instance \
  --db-instance-identifier scanner-db \
  --db-instance-class db.t3.micro \
  --engine postgres \
  --engine-version 14.7 \
  --master-username scanner_admin \
  --master-user-password YourSecurePassword123! \
  --allocated-storage 100 \
  --db-subnet-group-name scanner-subnet-group \
  --vpc-security-group-ids sg-xxxxxxxx \
  --publicly-accessible false \
  --storage-encrypted true \
  --region us-east-1
```

### 2.2 Create Database and User

```bash
# Get RDS endpoint
aws rds describe-db-instances \
  --db-instance-identifier scanner-db \
  --query 'DBInstances[0].Endpoint.Address' \
  --region us-east-1

# Connect to database
PGPASSWORD=YourSecurePassword123! psql -h scanner-db.xxxxx.rds.amazonaws.com \
  -U scanner_admin -d postgres -c "CREATE DATABASE scanner_db;"

# Create scanner user
PGPASSWORD=YourSecurePassword123! psql -h scanner-db.xxxxx.rds.amazonaws.com \
  -U scanner_admin -d scanner_db -c "CREATE USER scanner_user WITH PASSWORD 'ScannerPassword123!';"

# Grant permissions
PGPASSWORD=YourSecurePassword123! psql -h scanner-db.xxxxx.rds.amazonaws.com \
  -U scanner_admin -d scanner_db -c "GRANT ALL PRIVILEGES ON DATABASE scanner_db TO scanner_user;"
```

### 2.3 Create Scan Results Table

```bash
# Connect as scanner_user
PGPASSWORD=ScannerPassword123! psql -h scanner-db.xxxxx.rds.amazonaws.com \
  -U scanner_user -d scanner_db

# Create table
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

# Create indexes for better query performance
CREATE INDEX idx_image_name ON scan_results(image_name);
CREATE INDEX idx_scan_date ON scan_results(scan_date);
CREATE INDEX idx_status ON scan_results(status);
```

## 3. Amazon EKS (Elastic Kubernetes Service)

### 3.1 Create EKS Cluster

```bash
# Prerequisites: eksctl installed
brew install eksctl

# Create cluster
eksctl create cluster \
  --name scanner-cluster \
  --region us-east-1 \
  --nodegroup-name scanner-nodes \
  --node-type t3.medium \
  --nodes 2 \
  --nodes-min 2 \
  --nodes-max 5

# Verify cluster
kubectl get nodes
```

### 3.2 Update Kubernetes Manifests

Update `k8s/` manifests with ECR image URIs and RDS configuration:

```yaml
# k8s/api.yaml
spec:
  template:
    spec:
      containers:
      - name: api
        image: 123456789012.dkr.ecr.us-east-1.amazonaws.com/container-scanner:api-latest
        env:
        - name: DATABASE_URL
          value: "postgresql://scanner_user:ScannerPassword123!@scanner-db.xxxxx.rds.amazonaws.com:5432/scanner_db"
```

### 3.3 Deploy to EKS

```bash
# Create namespace
kubectl create namespace scanner

# Deploy manifests
kubectl apply -f k8s/

# Verify deployment
kubectl get pods -n scanner
kubectl get services -n scanner
```

### 3.4 Configure Load Balancer

```bash
# Create Network Load Balancer service
kubectl apply -f - <<EOF
apiVersion: v1
kind: Service
metadata:
  name: scanner-nlb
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

# Get load balancer URL
kubectl get svc scanner-nlb -n scanner
```

## 4. Environment Configuration

### 4.1 Create .env File

```bash
# AWS Configuration
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE
AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
AWS_ECR_REGISTRY_ID=123456789012

# RDS Configuration
AWS_RDS_ENDPOINT=scanner-db.xxxxx.rds.amazonaws.com
AWS_RDS_DATABASE=scanner_db
AWS_RDS_USER=scanner_user
AWS_RDS_PASSWORD=ScannerPassword123!
AWS_RDS_PORT=5432

# Application
APP_ENV=production
LOG_LEVEL=INFO
```

### 4.2 Store Secrets in AWS Secrets Manager

```bash
# Store database password
aws secretsmanager create-secret \
  --name scanner/rds-password \
  --secret-string "ScannerPassword123!" \
  --region us-east-1

# Store AWS credentials
aws secretsmanager create-secret \
  --name scanner/aws-credentials \
  --secret-string '{
    "access_key_id": "AKIAIOSFODNN7EXAMPLE",
    "secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
  }' \
  --region us-east-1
```

## 5. IAM Roles and Policies

### 5.1 Create IAM Policy for EKS

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ecr:GetDownloadUrlForLayer",
        "ecr:BatchGetImage",
        "ecr:PutImage",
        "ecr:InitiateLayerUpload",
        "ecr:UploadLayerPart",
        "ecr:CompleteLayerUpload",
        "ecr:DescribeImages",
        "ecr:DescribeRepositories"
      ],
      "Resource": "arn:aws:ecr:us-east-1:123456789012:repository/container-scanner"
    },
    {
      "Effect": "Allow",
      "Action": [
        "rds:DescribeDBInstances",
        "rds:DescribeDBClusters"
      ],
      "Resource": "arn:aws:rds:us-east-1:123456789012:db:scanner-db"
    },
    {
      "Effect": "Allow",
      "Action": [
        "secretsmanager:GetSecretValue",
        "secretsmanager:DescribeSecret"
      ],
      "Resource": "arn:aws:secretsmanager:us-east-1:123456789012:secret:scanner/*"
    }
  ]
}
```

### 5.2 Attach Policy to EKS Node Role

```bash
# Get EKS node role
NODE_ROLE=$(aws eks describe-nodegroup \
  --cluster-name scanner-cluster \
  --nodegroup-name scanner-nodes \
  --query 'nodegroup.nodeRole' \
  --output text \
  --region us-east-1)

# Attach policy
aws iam attach-role-policy \
  --role-name $(echo $NODE_ROLE | awk -F/ '{print $NF}') \
  --policy-arn arn:aws:iam::123456789012:policy/ScannerEKSPolicy
```

## 6. Monitoring and Logging

### 6.1 CloudWatch Logs

```bash
# Create log group
aws logs create-log-group \
  --log-group-name /aws/eks/scanner-cluster \
  --region us-east-1

# Create log stream
aws logs create-log-stream \
  --log-group-name /aws/eks/scanner-cluster \
  --log-stream-name api \
  --region us-east-1
```

### 6.2 CloudWatch Alarms

```bash
# High vulnerability count alarm
aws cloudwatch put-metric-alarm \
  --alarm-name scanner-high-vulnerabilities \
  --alarm-description "Alert when vulnerabilities exceed threshold" \
  --metric-name TotalVulnerabilities \
  --namespace ContainerScanner \
  --statistic Average \
  --period 300 \
  --threshold 50 \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 2
```

## 7. Backup and Recovery

### 7.1 RDS Backups

```bash
# Create manual snapshot
aws rds create-db-snapshot \
  --db-instance-identifier scanner-db \
  --db-snapshot-identifier scanner-db-backup-$(date +%Y%m%d) \
  --region us-east-1

# List snapshots
aws rds describe-db-snapshots \
  --db-instance-identifier scanner-db \
  --region us-east-1

# Restore from snapshot
aws rds restore-db-instance-from-db-snapshot \
  --db-instance-identifier scanner-db-restored \
  --db-snapshot-identifier scanner-db-backup-20240101 \
  --region us-east-1
```

### 7.2 Enable Multi-AZ for High Availability

```bash
aws rds modify-db-instance \
  --db-instance-identifier scanner-db \
  --multi-az \
  --backup-retention-period 30 \
  --apply-immediately \
  --region us-east-1
```

## 8. Cost Optimization

### 8.1 Auto-scaling

```bash
# Configure node auto-scaling
eksctl create nodegroup \
  --cluster=scanner-cluster \
  --name=scanner-nodes-auto \
  --node-type=t3.medium \
  --nodes=2 \
  --nodes-min=1 \
  --nodes-max=10 \
  --region us-east-1

# Install Cluster Autoscaler
helm repo add autoscaler https://kubernetes.github.io/autoscaler
helm install autoscaler autoscaler/cluster-autoscaler \
  --set autoDiscovery.clusterName=scanner-cluster \
  --namespace kube-system
```

### 8.2 Reserved Instances

```bash
# Check current capacity
aws ec2 describe-instances \
  --filters "Name=tag:eks:cluster-name,Values=scanner-cluster" \
  --region us-east-1

# Purchase reserved instances
aws ec2 purchase-reserved-instances-offering \
  --reserved-instances-offering-id <offering-id> \
  --instance-count 2 \
  --region us-east-1
```

## 9. Testing the Setup

```bash
# Test ECR connectivity
aws ecr describe-repositories --region us-east-1

# Test RDS connectivity
PGPASSWORD=ScannerPassword123! psql -h scanner-db.xxxxx.rds.amazonaws.com \
  -U scanner_user -d scanner_db -c "SELECT version();"

# Test EKS deployment
kubectl get all -n scanner

# Test application
kubectl port-forward -n scanner svc/api 8000:8000 &
curl http://localhost:8000/health
```

## 10. Cleanup

```bash
# Delete EKS cluster
eksctl delete cluster --name=scanner-cluster --region us-east-1

# Delete RDS instance
aws rds delete-db-instance \
  --db-instance-identifier scanner-db \
  --skip-final-snapshot \
  --region us-east-1

# Delete ECR repository
aws ecr delete-repository \
  --repository-name container-scanner \
  --force \
  --region us-east-1
```

## Troubleshooting

### EKS Node Not Ready
```bash
kubectl describe node <node-name>
kubectl logs <pod-name> -n kube-system
```

### RDS Connection Issues
```bash
# Check security group
aws ec2 describe-security-groups --region us-east-1

# Check DB instance
aws rds describe-db-instances --db-instance-identifier scanner-db --region us-east-1
```

### ECR Push Errors
```bash
# Re-authenticate
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com
```

## References

- [AWS ECR Documentation](https://docs.aws.amazon.com/AmazonECR/latest/userguide/)
- [AWS RDS Documentation](https://docs.aws.amazon.com/rds/)
- [AWS EKS Documentation](https://docs.aws.amazon.com/eks/)
- [eksctl Documentation](https://eksctl.io/)
