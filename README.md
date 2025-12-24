# Container Vulnerability Scanner

A complete container security scanning platform that analyzes Docker images for known CVEs (Common Vulnerabilities and Exposures) using Trivy. The system includes an API for submitting scans, a worker for processing scans, a PostgreSQL database for storing results, a React dashboard for visualization, and ArgoCD for GitOps deployment automation.

## 🏗️ Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  Dashboard  │────▶│     API     │────▶│ PostgreSQL  │
│   (React)   │     │  (FastAPI)  │     │  Database   │
└─────────────┘     └─────────────┘     └─────────────┘
                            │
                            ▼
                    ┌─────────────┐
                    │   Worker    │
                    │  (Trivy)    │
                    └─────────────┘
```

## 🛠️ Technologies

- **Docker** - Containerization for API, Worker, and Dashboard services
- **KinD (Kubernetes in Docker)** - Local Kubernetes cluster
- **Kubernetes** - Orchestration and deployment
- **Trivy CLI** - Vulnerability scanning engine
- **FastAPI** - REST API framework
- **PostgreSQL** - Database for scan results and metadata
- **ArgoCD** - GitOps deployment automation
- **React** - Frontend dashboard

## 📋 Prerequisites

- Docker and Docker Compose
- KinD (Kubernetes in Docker)
- kubectl
- Node.js 18+ (for local dashboard development)
- Python 3.10+ (for local API development)

## 🚀 Quick Start

### Option 1: Docker Compose (Development)

1. **Start all services:**
   ```bash
   docker-compose up --build
   ```

2. **Access the services:**
   - API: http://localhost:8000
   - API Docs: http://localhost:8000/docs
   - Dashboard: http://localhost:3000 (if running locally)

### Option 2: Kubernetes with KinD (Production-like)

1. **Setup KinD cluster:**
   ```bash
   ./scripts/setup-kind.sh
   ```

2. **Build and load images:**
   ```bash
   ./scripts/build-and-load-images.sh
   ```

3. **Deploy to Kubernetes:**
   ```bash
   kubectl apply -f k8s/
   ```

4. **Access services:**
   - Dashboard: http://localhost:30080
   - API: Port forward or use ingress

## 📁 Project Structure

```
container-vuln-scanner/
├── api/                    # FastAPI application
│   ├── main.py            # API endpoints
│   ├── database.py        # Database models and connection
│   ├── worker.py          # Worker logic (shared)
│   ├── Dockerfile         # API container image
│   └── requirements.txt   # Python dependencies
├── worker/                 # Worker service
│   ├── Dockerfile         # Worker container image (with Trivy)
│   └── requirements.txt   # Python dependencies
├── dashboard/              # React frontend
│   ├── src/
│   │   ├── App.jsx       # Main dashboard component
│   │   └── App.css       # Styles
│   ├── Dockerfile         # Dashboard container image
│   └── package.json       # Node dependencies
├── k8s/                    # Kubernetes manifests
│   ├── namespace.yaml     # Scanner namespace
│   ├── postgres-pvc.yaml  # Persistent volume claim
│   ├── postgres.yaml      # PostgreSQL deployment
│   ├── api.yaml          # API deployment
│   ├── worker.yaml       # Worker deployment
│   ├── dashboard.yaml    # Dashboard deployment
│   ├── ingress.yaml      # Ingress configuration
│   └── kustomization.yaml # Kustomize config
├── argocd/                 # ArgoCD configurations
│   ├── app.yaml          # ArgoCD Application
│   └── app-project.yaml  # ArgoCD Project
├── scripts/                # Setup scripts
│   ├── setup-kind.sh     # KinD cluster setup
│   └── build-and-load-images.sh # Image build script
└── docker-compose.yml     # Docker Compose configuration
```

## 🔌 API Endpoints

### POST `/scan?image_name=<image_name>`
Submit a Docker image for scanning.

**Example:**
```bash
curl -X POST "http://localhost:8000/scan?image_name=nginx:latest"
```

**Response:**
```json
{
  "message": "Scan request added to queue",
  "scan_id": 1,
  "image_name": "nginx:latest",
  "status": "pending"
}
```

### GET `/history`
Get all scan results.

**Example:**
```bash
curl http://localhost:8000/history
```

**Response:**
```json
[
  {
    "id": 1,
    "image_name": "nginx:latest",
    "scan_date": "2024-01-15T10:30:00",
    "status": "done",
    "total_vulnerabilities": 15,
    "critical": 2,
    "high": 5,
    "medium": 6,
    "low": 2
  }
]
```

### GET `/`
Health check endpoint.

## 🔄 How It Works

1. **Submit Scan**: User submits a Docker image name via API or Dashboard
2. **Queue**: API creates a scan record with status "pending" in PostgreSQL
3. **Worker Processing**: Worker continuously polls for pending scans
4. **Trivy Scan**: Worker runs Trivy to scan the Docker image
5. **Store Results**: Worker updates the database with vulnerability counts
6. **Display**: Dashboard shows scan results with severity breakdown

## 🎯 Deployment with ArgoCD

### Setup ArgoCD

1. **Get ArgoCD admin password:**
   ```bash
   kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d
   ```

2. **Port forward ArgoCD server:**
   ```bash
   kubectl port-forward svc/argocd-server -n argocd 8080:443
   ```

3. **Access ArgoCD UI:**
   - URL: https://localhost:8080
   - Username: `admin`
   - Password: (from step 1)

### Create ArgoCD Application

1. **Update `argocd/app.yaml`** with your Git repository URL
2. **Apply ArgoCD Application:**
   ```bash
   kubectl apply -f argocd/app-project.yaml
   kubectl apply -f argocd/app.yaml
   ```

3. **Sync via UI or CLI:**
   ```bash
   argocd app sync container-vuln-scanner
   ```

## 🧪 Testing

### Test API Locally

```bash
# Start PostgreSQL
docker run -d --name postgres -e POSTGRES_PASSWORD=123 -e POSTGRES_DB=scanner -p 5432:5432 postgres:14

# Set environment variable
export DATABASE_URL=postgresql://postgres:123@localhost:5432/scanner

# Run API
cd api
python -m uvicorn main:app --reload

# Run Worker (in another terminal)
python worker.py
```

### Test Dashboard Locally

```bash
cd dashboard
npm install
npm run dev
```

## 📊 Database Schema

```sql
CREATE TABLE scan_results (
    id SERIAL PRIMARY KEY,
    image_name VARCHAR NOT NULL,
    scan_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR DEFAULT 'pending',
    total_vulnerabilities INTEGER DEFAULT 0,
    critical_count INTEGER DEFAULT 0,
    high_count INTEGER DEFAULT 0,
    medium_count INTEGER DEFAULT 0,
    low_count INTEGER DEFAULT 0
);
```

## 🔧 Configuration

### Environment Variables

**API & Worker:**
- `DATABASE_URL`: PostgreSQL connection string
  - Format: `postgresql://user:password@host:port/database`

**Dashboard:**
- `VITE_API_URL`: API base URL (default: `http://localhost:8000`)

### Kubernetes Configuration

Update the following in `k8s/` manifests:
- Database credentials in `postgres.yaml`
- Image names and tags
- Resource limits and requests
- Ingress hostnames

## 🐛 Troubleshooting

### Worker not scanning images

1. Check worker logs:
   ```bash
   kubectl logs -n scanner deployment/scanner-worker
   ```

2. Ensure Docker socket is accessible (for Docker-in-Docker):
   ```bash
   kubectl get deployment scanner-worker -n scanner -o yaml
   ```

### Database connection issues

1. Verify PostgreSQL is running:
   ```bash
   kubectl get pods -n scanner | grep postgres
   ```

2. Check connection string format in deployment manifests

### Dashboard not loading data

1. Check API URL configuration
2. Verify CORS settings in API
3. Check browser console for errors

## 📝 Development

### Adding New Features

1. **API Endpoints**: Add routes in `api/main.py`
2. **Database Models**: Update `api/database.py`
3. **Worker Logic**: Modify `api/worker.py`
4. **Dashboard**: Update `dashboard/src/App.jsx`

### Building Images

```bash
# API
docker build -t scanner-api:latest ./api

# Worker
docker build -t scanner-worker:latest -f worker/Dockerfile .

# Dashboard
docker build -t scanner-dashboard:latest ./dashboard
```

## ☁️ Cloud Extensions (Bonus Features)

The scanner can be extended to integrate with major cloud providers for container registry scanning, managed databases, and Kubernetes services.

### AWS Integration
- **ECR (Elastic Container Registry)**: Scan container images from Amazon ECR
- **RDS (Relational Database Service)**: Store scan results in PostgreSQL or MySQL
- **EKS (Elastic Kubernetes Service)**: Deploy scanner on managed Kubernetes
- **Setup Guide**: [AWS_SETUP.md](cloud/aws/AWS_SETUP.md)
- **Implementation**: [aws-integration.py](cloud/aws/aws-integration.py)

### Azure Integration
- **ACR (Azure Container Registry)**: Scan images from ACR
- **Azure SQL Database**: Store scan results in managed SQL
- **AKS (Azure Kubernetes Service)**: Deploy on managed AKS
- **Setup Guide**: [AZURE_SETUP.md](cloud/azure/AZURE_SETUP.md)
- **Implementation**: [azure-integration.py](cloud/azure/azure-integration.py)

### GCP Integration
- **Artifact Registry**: Scan images from Google Artifact Registry
- **Cloud SQL**: Store scan results in managed SQL
- **GKE (Google Kubernetes Engine)**: Deploy on managed GKE
- **Setup Guide**: [GCP_SETUP.md](cloud/gcp/GCP_SETUP.md)
- **Implementation**: [gcp-integration.py](cloud/gcp/gcp-integration.py)

### Cloud Extensions Documentation
- **Complete Guide**: [CLOUD_EXTENSIONS.md](CLOUD_EXTENSIONS.md)
- **Implementation Architecture**: Multi-cloud adapter pattern
- **Security Best Practices**: IAM, encryption, network policies
- **Cost Optimization**: Auto-scaling, reserved instances, spot instances

## 📄 License

This project is open source and available under the MIT License.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📞 Support

For issues and questions, please open an issue on GitHub.

