"""
AWS Cloud Integration Module

This module provides integration with AWS services for container scanning:
- Amazon ECR: Scan images from Elastic Container Registry
- Amazon RDS: Store scan results in Relational Database Service
- Amazon EKS: Deploy scanner on Elastic Kubernetes Service
"""

import boto3
import json
import logging
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class ECRScanner:
    """
    Integration with Amazon Elastic Container Registry (ECR)
    
    Enables scanning of container images stored in ECR and retrieval
    of image metadata and vulnerability information.
    """
    
    def __init__(self, region: str = "us-east-1", registry_id: Optional[str] = None):
        """
        Initialize ECR Scanner
        
        Args:
            region: AWS region
            registry_id: AWS account ID (defaults to current account)
        """
        self.region = region
        self.registry_id = registry_id
        self.ecr_client = boto3.client("ecr", region_name=region)
        logger.info(f"Initialized ECR Scanner for region {region}")
    
    def get_repositories(self) -> List[Dict]:
        """
        Retrieve all repositories from ECR
        
        Returns:
            List of repository information
        """
        try:
            response = self.ecr_client.describe_repositories()
            repositories = response.get("repositories", [])
            logger.info(f"Found {len(repositories)} repositories in ECR")
            return repositories
        except Exception as e:
            logger.error(f"Error retrieving repositories: {e}")
            return []
    
    def get_images(self, repository_name: str) -> List[Dict]:
        """
        Get all images in a repository
        
        Args:
            repository_name: Name of the ECR repository
            
        Returns:
            List of image details
        """
        try:
            response = self.ecr_client.describe_images(
                repositoryName=repository_name,
                registryId=self.registry_id
            )
            images = response.get("imageDetails", [])
            logger.info(f"Found {len(images)} images in {repository_name}")
            return images
        except Exception as e:
            logger.error(f"Error retrieving images from {repository_name}: {e}")
            return []
    
    def get_image_uri(self, repository_name: str, image_tag: str) -> str:
        """
        Construct ECR image URI for scanning
        
        Args:
            repository_name: Repository name
            image_tag: Image tag (or digest)
            
        Returns:
            Full ECR image URI
        """
        registry_id = self.registry_id or self._get_account_id()
        return f"{registry_id}.dkr.ecr.{self.region}.amazonaws.com/{repository_name}:{image_tag}"
    
    def _get_account_id(self) -> str:
        """Get current AWS account ID"""
        try:
            sts = boto3.client("sts")
            account_id = sts.get_caller_identity()["Account"]
            return account_id
        except Exception as e:
            logger.error(f"Error getting account ID: {e}")
            return ""


class RDSConnection:
    """
    Integration with Amazon RDS for storing scan results
    
    Manages database connections and operations for storing and
    retrieving vulnerability scan results from RDS PostgreSQL or MySQL.
    """
    
    def __init__(self, 
                 endpoint: str,
                 database: str,
                 username: str,
                 password: str,
                 port: int = 5432,
                 engine: str = "postgresql"):
        """
        Initialize RDS Connection
        
        Args:
            endpoint: RDS endpoint address
            database: Database name
            username: Database username
            password: Database password
            port: Database port (default: 5432 for PostgreSQL)
            engine: Database engine (postgresql or mysql)
        """
        self.endpoint = endpoint
        self.database = database
        self.username = username
        self.password = password
        self.port = port
        self.engine = engine
        self.connection = None
        logger.info(f"Initialized RDS Connection to {endpoint}:{port}/{database}")
    
    def connect(self):
        """Establish database connection"""
        try:
            if self.engine == "postgresql":
                import psycopg2
                self.connection = psycopg2.connect(
                    host=self.endpoint,
                    database=self.database,
                    user=self.username,
                    password=self.password,
                    port=self.port
                )
            elif self.engine == "mysql":
                import mysql.connector
                self.connection = mysql.connector.connect(
                    host=self.endpoint,
                    database=self.database,
                    user=self.username,
                    password=self.password,
                    port=self.port
                )
            logger.info(f"Connected to RDS database {self.database}")
        except Exception as e:
            logger.error(f"Error connecting to RDS: {e}")
            raise
    
    def store_scan_result(self, scan_data: Dict) -> bool:
        """
        Store scan result in RDS
        
        Args:
            scan_data: Dictionary containing scan results
            
        Returns:
            True if successful, False otherwise
        """
        if not self.connection:
            self.connect()
        
        try:
            cursor = self.connection.cursor()
            
            query = """
            INSERT INTO scan_results 
            (image_name, scan_date, status, total_vulnerabilities, 
             critical_count, high_count, medium_count, low_count, raw_result)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            values = (
                scan_data.get("image_name"),
                datetime.utcnow(),
                scan_data.get("status", "completed"),
                scan_data.get("total_vulnerabilities", 0),
                scan_data.get("critical_count", 0),
                scan_data.get("high_count", 0),
                scan_data.get("medium_count", 0),
                scan_data.get("low_count", 0),
                json.dumps(scan_data)
            )
            
            cursor.execute(query, values)
            self.connection.commit()
            logger.info(f"Stored scan result for {scan_data.get('image_name')}")
            return True
        except Exception as e:
            logger.error(f"Error storing scan result: {e}")
            if self.connection:
                self.connection.rollback()
            return False
    
    def get_scan_history(self, repository: str, limit: int = 10) -> List[Dict]:
        """
        Retrieve scan history for a repository
        
        Args:
            repository: Repository name
            limit: Maximum number of results
            
        Returns:
            List of scan records
        """
        if not self.connection:
            self.connect()
        
        try:
            cursor = self.connection.cursor()
            query = """
            SELECT id, image_name, scan_date, status, total_vulnerabilities,
                   critical_count, high_count, medium_count, low_count
            FROM scan_results
            WHERE image_name LIKE %s
            ORDER BY scan_date DESC
            LIMIT %s
            """
            cursor.execute(query, (f"{repository}%", limit))
            
            columns = [desc[0] for desc in cursor.description]
            results = [dict(zip(columns, row)) for row in cursor.fetchall()]
            return results
        except Exception as e:
            logger.error(f"Error retrieving scan history: {e}")
            return []


class AWSIntegration:
    """
    Main AWS integration class combining ECR and RDS functionality
    """
    
    def __init__(self, config: Dict):
        """
        Initialize AWS Integration
        
        Args:
            config: Configuration dictionary with AWS settings
        """
        self.config = config
        self.ecr = ECRScanner(
            region=config.get("region", "us-east-1"),
            registry_id=config.get("registry_id")
        )
        self.rds = RDSConnection(
            endpoint=config.get("rds_endpoint"),
            database=config.get("rds_database"),
            username=config.get("rds_user"),
            password=config.get("rds_password"),
            port=config.get("rds_port", 5432),
            engine=config.get("rds_engine", "postgresql")
        )
    
    def scan_ecr_image(self, repository: str, image_tag: str) -> Dict:
        """
        Scan an ECR image using Trivy
        
        Args:
            repository: ECR repository name
            image_tag: Image tag to scan
            
        Returns:
            Scan result dictionary
        """
        import subprocess
        
        image_uri = self.ecr.get_image_uri(repository, image_tag)
        logger.info(f"Scanning ECR image: {image_uri}")
        
        try:
            result = subprocess.run(
                ["trivy", "image", image_uri],
                capture_output=True,
                text=True,
                timeout=600
            )
            
            scan_result = {
                "image_name": f"{repository}:{image_tag}",
                "status": "completed",
                "raw_output": result.stdout,
                "error": result.stderr if result.returncode != 0 else None
            }
            
            # Parse vulnerabilities count from output
            # This is a simplified example - actual parsing depends on Trivy format
            scan_result["total_vulnerabilities"] = result.stdout.count("CRITICAL") + \
                                                   result.stdout.count("HIGH") + \
                                                   result.stdout.count("MEDIUM") + \
                                                   result.stdout.count("LOW")
            
            return scan_result
        except Exception as e:
            logger.error(f"Error scanning image {image_uri}: {e}")
            return {
                "image_name": f"{repository}:{image_tag}",
                "status": "failed",
                "error": str(e)
            }


# Example usage
if __name__ == "__main__":
    config = {
        "region": "us-east-1",
        "registry_id": "123456789012",
        "rds_endpoint": "scanner-db.xxxxx.rds.amazonaws.com",
        "rds_database": "scanner_db",
        "rds_user": "scanner_user",
        "rds_password": "password",
        "rds_port": 5432,
        "rds_engine": "postgresql"
    }
    
    aws_integration = AWSIntegration(config)
    
    # Get repositories
    repos = aws_integration.ecr.get_repositories()
    logger.info(f"Repositories: {repos}")
    
    # Get images from repository
    if repos:
        repo_name = repos[0]["repositoryName"]
        images = aws_integration.ecr.get_images(repo_name)
        logger.info(f"Images in {repo_name}: {images}")
