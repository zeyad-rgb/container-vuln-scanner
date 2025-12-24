# AWS Cloud Extensions

## Features

### 1. S3 Storage for Scan Results
- Store scan results and reports in S3 buckets
- Archive historical scans
- Enable versioning and lifecycle policies

### 2. EKS Deployment
- Deploy scanner services on Amazon EKS
- Use ECR for container images
- Auto-scaling based on scan queue

### 3. Lambda Functions
- Serverless scan triggers
- Event-driven scanning
- Cost-effective for sporadic scans

## Setup Instructions

### Prerequisites
- AWS CLI configured
- kubectl configured for EKS
- Terraform (optional)

### 1. S3 Configuration

```bash
# Create S3 bucket for scan results
aws s3 mb s3://container-scanner-results

# Configure bucket policy
aws s3api put-bucket-policy --bucket container-scanner-results --policy file://cloud/aws/s3-policy.json
```

### 2. EKS Deployment

```bash
# Create EKS cluster
eksctl create cluster --name scanner-cluster --region us-east-1

# Deploy application
kubectl apply -f cloud/aws/eks/
```

### 3. Lambda Function

```bash
# Deploy Lambda function
cd cloud/aws/lambda
zip -r function.zip .
aws lambda create-function \
  --function-name trigger-scan \
  --runtime python3.10 \
  --handler handler.lambda_handler \
  --zip-file fileb://function.zip
```

## Architecture

```
┌─────────┐     ┌──────────┐     ┌─────────┐
│   S3    │◄────│   EKS    │────►│  ECR    │
│ Storage │     │ Services │     │ Images  │
└─────────┘     └──────────┘     └─────────┘
                       │
                       ▼
                 ┌──────────┐
                 │  Lambda  │
                 │ Function │
                 └──────────┘
```

