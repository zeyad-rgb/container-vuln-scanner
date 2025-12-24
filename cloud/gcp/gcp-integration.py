"""
GCP Cloud Integration Module

This module provides integration with Google Cloud services for container scanning:
- Google Artifact Registry: Scan images from Artifact Registry
- Google Cloud SQL: Store scan results
- Google Kubernetes Engine (GKE): Deploy scanner on GKE
"""

import logging
import json
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class ArtifactRegistryScanner:
    """
    Integration with Google Artifact Registry
    
    Enables scanning of container images stored in Artifact Registry
    and retrieval of image metadata and vulnerability information.
    """
    
    def __init__(self, project_id: str, region: str, repository: str):
        """
        Initialize Artifact Registry Scanner
        
        Args:
            project_id: GCP project ID
            region: Artifact Registry region
            repository: Artifact Registry repository name
        """
        self.project_id = project_id
        self.region = region
        self.repository = repository
        logger.info(f"Initialized Artifact Registry Scanner for {project_id}/{region}/{repository}")
    
    def get_repositories(self) -> List[Dict]:
        """
        Retrieve all repositories from Artifact Registry
        
        Returns:
            List of repository information
        """
        try:
            from google.cloud import artifactregistry_v1
            
            client = artifactregistry_v1.RepositoryServiceClient()
            parent = f"projects/{self.project_id}/locations/{self.region}"
            
            repositories = []
            for repo in client.list_repositories(request={"parent": parent}):
                repositories.append({
                    "name": repo.name.split("/")[-1],
                    "format": repo.format_.name,
                    "create_time": repo.create_time,
                    "description": repo.description
                })
            
            logger.info(f"Found {len(repositories)} repositories in Artifact Registry")
            return repositories
        except Exception as e:
            logger.error(f"Error retrieving repositories: {e}")
            return []
    
    def get_images(self, repository: str) -> List[Dict]:
        """
        Get all images/tags in a repository
        
        Args:
            repository: Artifact Registry repository name
            
        Returns:
            List of image details
        """
        try:
            from google.cloud import artifactregistry_v1
            
            client = artifactregistry_v1.DockerRepositoryServiceClient()
            parent = f"projects/{self.project_id}/locations/{self.region}/repositories/{repository}"
            
            images = []
            for image in client.list_docker_images(request={"parent": parent}):
                images.append({
                    "name": image.name,
                    "uri": image.uri,
                    "image_summary": image.image_summary,
                    "build_time": image.build_time,
                    "update_time": image.update_time
                })
            
            logger.info(f"Found {len(images)} images in {repository}")
            return images
        except Exception as e:
            logger.error(f"Error retrieving images from {repository}: {e}")
            return []
    
    def get_image_uri(self, repository: str, image_name: str, tag: str = "latest") -> str:
        """
        Construct Artifact Registry image URI for scanning
        
        Args:
            repository: Repository name
            image_name: Image name
            tag: Image tag
            
        Returns:
            Full Artifact Registry image URI
        """
        return f"{self.region}-docker.pkg.dev/{self.project_id}/{repository}/{image_name}:{tag}"


class CloudSQLConnection:
    """
    Integration with Google Cloud SQL for storing scan results
    
    Manages database connections and operations for storing and
    retrieving vulnerability scan results from Cloud SQL.
    """
    
    def __init__(self,
                 project_id: str,
                 instance: str,
                 database: str,
                 username: str,
                 password: str,
                 host: Optional[str] = None,
                 port: int = 5432,
                 engine: str = "postgresql"):
        """
        Initialize Cloud SQL Connection
        
        Args:
            project_id: GCP project ID
            instance: Cloud SQL instance connection name
            database: Database name
            username: Database username
            password: Database password
            host: Database host (uses Cloud SQL proxy if not provided)
            port: Database port (default: 5432 for PostgreSQL)
            engine: Database engine (postgresql or mysql)
        """
        self.project_id = project_id
        self.instance = instance
        self.database = database
        self.username = username
        self.password = password
        self.host = host or "127.0.0.1"
        self.port = port
        self.engine = engine
        self.connection = None
        logger.info(f"Initialized Cloud SQL Connection to {instance}/{database}")
    
    def connect(self):
        """Establish database connection"""
        try:
            if self.engine == "postgresql":
                import psycopg2
                
                self.connection = psycopg2.connect(
                    host=self.host,
                    database=self.database,
                    user=self.username,
                    password=self.password,
                    port=self.port
                )
            elif self.engine == "mysql":
                import mysql.connector
                
                self.connection = mysql.connector.connect(
                    host=self.host,
                    database=self.database,
                    user=self.username,
                    password=self.password,
                    port=self.port
                )
            logger.info(f"Connected to Cloud SQL database {self.database}")
        except Exception as e:
            logger.error(f"Error connecting to Cloud SQL: {e}")
            raise
    
    def create_tables(self):
        """Create scan results table if it doesn't exist"""
        if not self.connection:
            self.connect()
        
        try:
            cursor = self.connection.cursor()
            
            if self.engine == "postgresql":
                create_table_query = """
                CREATE TABLE IF NOT EXISTS scan_results (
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
                )
                """
            elif self.engine == "mysql":
                create_table_query = """
                CREATE TABLE IF NOT EXISTS scan_results (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    image_name VARCHAR(255) NOT NULL,
                    scan_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status VARCHAR(50),
                    total_vulnerabilities INT,
                    critical_count INT,
                    high_count INT,
                    medium_count INT,
                    low_count INT,
                    raw_result LONGTEXT
                )
                """
            
            cursor.execute(create_table_query)
            self.connection.commit()
            logger.info("Ensured scan_results table exists")
        except Exception as e:
            logger.error(f"Error creating table: {e}")
            raise
    
    def store_scan_result(self, scan_data: Dict) -> bool:
        """
        Store scan result in Cloud SQL
        
        Args:
            scan_data: Dictionary containing scan results
            
        Returns:
            True if successful, False otherwise
        """
        if not self.connection:
            self.connect()
        
        try:
            cursor = self.connection.cursor()
            
            if self.engine == "postgresql":
                query = """
                INSERT INTO scan_results 
                (image_name, status, total_vulnerabilities, 
                 critical_count, high_count, medium_count, low_count, raw_result)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """
            elif self.engine == "mysql":
                query = """
                INSERT INTO scan_results 
                (image_name, status, total_vulnerabilities, 
                 critical_count, high_count, medium_count, low_count, raw_result)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """
            
            values = (
                scan_data.get("image_name"),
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
            
            if self.engine == "postgresql":
                query = """
                SELECT id, image_name, scan_date, status, total_vulnerabilities,
                       critical_count, high_count, medium_count, low_count
                FROM scan_results
                WHERE image_name LIKE %s
                ORDER BY scan_date DESC
                LIMIT %s
                """
                cursor.execute(query, (f"{repository}%", limit))
            elif self.engine == "mysql":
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


class GCPIntegration:
    """
    Main GCP integration class combining Artifact Registry and Cloud SQL functionality
    """
    
    def __init__(self, config: Dict):
        """
        Initialize GCP Integration
        
        Args:
            config: Configuration dictionary with GCP settings
        """
        self.config = config
        
        self.artifact_registry = ArtifactRegistryScanner(
            project_id=config.get("project_id"),
            region=config.get("artifact_registry_region", "us-central1"),
            repository=config.get("artifact_registry_repo", "docker")
        )
        
        self.cloud_sql = CloudSQLConnection(
            project_id=config.get("project_id"),
            instance=config.get("cloud_sql_instance"),
            database=config.get("cloud_sql_database", "scanner_db"),
            username=config.get("cloud_sql_user", "scanner_user"),
            password=config.get("cloud_sql_password"),
            host=config.get("cloud_sql_host"),
            port=config.get("cloud_sql_port", 5432),
            engine=config.get("cloud_sql_engine", "postgresql")
        )
    
    def scan_artifact_registry_image(self, repository: str, image_name: str, tag: str = "latest") -> Dict:
        """
        Scan an Artifact Registry image using Trivy
        
        Args:
            repository: Artifact Registry repository name
            image_name: Image name
            tag: Image tag to scan
            
        Returns:
            Scan result dictionary
        """
        import subprocess
        
        image_uri = self.artifact_registry.get_image_uri(repository, image_name, tag)
        logger.info(f"Scanning Artifact Registry image: {image_uri}")
        
        try:
            result = subprocess.run(
                ["trivy", "image", image_uri],
                capture_output=True,
                text=True,
                timeout=600
            )
            
            scan_result = {
                "image_name": f"{repository}/{image_name}:{tag}",
                "status": "completed",
                "raw_output": result.stdout,
                "error": result.stderr if result.returncode != 0 else None
            }
            
            # Parse vulnerabilities count from output
            scan_result["total_vulnerabilities"] = result.stdout.count("CRITICAL") + \
                                                   result.stdout.count("HIGH") + \
                                                   result.stdout.count("MEDIUM") + \
                                                   result.stdout.count("LOW")
            
            return scan_result
        except Exception as e:
            logger.error(f"Error scanning image {image_uri}: {e}")
            return {
                "image_name": f"{repository}/{image_name}:{tag}",
                "status": "failed",
                "error": str(e)
            }


# Example usage
if __name__ == "__main__":
    config = {
        "project_id": "my-gcp-project",
        "artifact_registry_region": "us-central1",
        "artifact_registry_repo": "docker",
        "cloud_sql_instance": "my-project:us-central1:scanner-db",
        "cloud_sql_database": "scanner_db",
        "cloud_sql_user": "scanner_user",
        "cloud_sql_password": "password",
        "cloud_sql_port": 5432,
        "cloud_sql_engine": "postgresql"
    }
    
    gcp_integration = GCPIntegration(config)
    
    # Get repositories
    repos = gcp_integration.artifact_registry.get_repositories()
    logger.info(f"Repositories: {repos}")
    
    # Get images from repository
    if repos:
        images = gcp_integration.artifact_registry.get_images(gcp_integration.artifact_registry.repository)
        logger.info(f"Images: {images}")
    
    # Create tables if needed
    gcp_integration.cloud_sql.create_tables()
