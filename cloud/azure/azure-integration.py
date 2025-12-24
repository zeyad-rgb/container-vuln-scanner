"""
Azure Cloud Integration Module

This module provides integration with Azure services for container scanning:
- Azure Container Registry (ACR): Scan images from ACR
- Azure SQL Database: Store scan results
- Azure Kubernetes Service (AKS): Deploy scanner on AKS
"""

import logging
import json
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class ACRScanner:
    """
    Integration with Azure Container Registry (ACR)
    
    Enables scanning of container images stored in ACR and retrieval
    of image metadata and vulnerability information.
    """
    
    def __init__(self, login_server: str, credential):
        """
        Initialize ACR Scanner
        
        Args:
            login_server: ACR login server (e.g., myregistry.azurecr.io)
            credential: Azure credential object
        """
        self.login_server = login_server
        self.credential = credential
        logger.info(f"Initialized ACR Scanner for {login_server}")
    
    def get_repositories(self) -> List[Dict]:
        """
        Retrieve all repositories from ACR
        
        Returns:
            List of repository information
        """
        try:
            from azure.containerregistry import ContainerRegistryClient
            
            client = ContainerRegistryClient(
                endpoint=f"https://{self.login_server}",
                credential=self.credential
            )
            
            repositories = []
            for repo in client.list_repository_names():
                repositories.append({
                    "name": repo,
                    "login_server": self.login_server
                })
            
            logger.info(f"Found {len(repositories)} repositories in ACR")
            return repositories
        except Exception as e:
            logger.error(f"Error retrieving repositories: {e}")
            return []
    
    def get_images(self, repository_name: str) -> List[Dict]:
        """
        Get all images/tags in a repository
        
        Args:
            repository_name: Name of the ACR repository
            
        Returns:
            List of image details
        """
        try:
            from azure.containerregistry import ContainerRegistryClient
            
            client = ContainerRegistryClient(
                endpoint=f"https://{self.login_server}",
                credential=self.credential
            )
            
            images = []
            for manifest in client.list_manifests(repository_name):
                images.append({
                    "repository": repository_name,
                    "digest": manifest.digest,
                    "tags": manifest.tags,
                    "created_time": manifest.created_time,
                    "last_updated_time": manifest.last_update_time,
                    "size": manifest.manifest_media_type
                })
            
            logger.info(f"Found {len(images)} manifests in {repository_name}")
            return images
        except Exception as e:
            logger.error(f"Error retrieving images from {repository_name}: {e}")
            return []
    
    def get_image_uri(self, repository_name: str, image_tag: str) -> str:
        """
        Construct ACR image URI for scanning
        
        Args:
            repository_name: Repository name
            image_tag: Image tag
            
        Returns:
            Full ACR image URI
        """
        return f"{self.login_server}/{repository_name}:{image_tag}"


class AzureSQLConnection:
    """
    Integration with Azure SQL Database for storing scan results
    
    Manages database connections and operations for storing and
    retrieving vulnerability scan results from Azure SQL.
    """
    
    def __init__(self,
                 server: str,
                 database: str,
                 username: str,
                 password: str,
                 port: int = 1433):
        """
        Initialize Azure SQL Connection
        
        Args:
            server: Azure SQL server name or FQDN
            database: Database name
            username: Database username
            password: Database password
            port: Database port (default: 1433)
        """
        self.server = server
        self.database = database
        self.username = username
        self.password = password
        self.port = port
        self.connection = None
        logger.info(f"Initialized Azure SQL Connection to {server}:{port}/{database}")
    
    def connect(self):
        """Establish database connection"""
        try:
            import pyodbc
            
            driver = "{ODBC Driver 17 for SQL Server}"
            connection_string = (
                f"Driver={driver};"
                f"Server=tcp:{self.server},{self.port};"
                f"Database={self.database};"
                f"Uid={self.username};"
                f"Pwd={self.password};"
                f"Encrypt=yes;"
                f"TrustServerCertificate=no;"
                f"Connection Timeout=30;"
            )
            
            self.connection = pyodbc.connect(connection_string)
            logger.info(f"Connected to Azure SQL database {self.database}")
        except Exception as e:
            logger.error(f"Error connecting to Azure SQL: {e}")
            raise
    
    def create_tables(self):
        """Create scan results table if it doesn't exist"""
        if not self.connection:
            self.connect()
        
        try:
            cursor = self.connection.cursor()
            
            create_table_query = """
            IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='scan_results' AND xtype='U')
            BEGIN
                CREATE TABLE scan_results (
                    id INT PRIMARY KEY IDENTITY(1,1),
                    image_name NVARCHAR(MAX) NOT NULL,
                    scan_date DATETIME DEFAULT GETUTCDATE(),
                    status NVARCHAR(50),
                    total_vulnerabilities INT,
                    critical_count INT,
                    high_count INT,
                    medium_count INT,
                    low_count INT,
                    raw_result NVARCHAR(MAX)
                )
            END
            """
            
            cursor.execute(create_table_query)
            self.connection.commit()
            logger.info("Ensured scan_results table exists")
        except Exception as e:
            logger.error(f"Error creating table: {e}")
            raise
    
    def store_scan_result(self, scan_data: Dict) -> bool:
        """
        Store scan result in Azure SQL
        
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
            (image_name, status, total_vulnerabilities, 
             critical_count, high_count, medium_count, low_count, raw_result)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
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
            query = """
            SELECT TOP ? id, image_name, scan_date, status, total_vulnerabilities,
                   critical_count, high_count, medium_count, low_count
            FROM scan_results
            WHERE image_name LIKE ?
            ORDER BY scan_date DESC
            """
            cursor.execute(query, (limit, f"{repository}%"))
            
            columns = [desc[0] for desc in cursor.description]
            results = [dict(zip(columns, row)) for row in cursor.fetchall()]
            return results
        except Exception as e:
            logger.error(f"Error retrieving scan history: {e}")
            return []


class AzureIntegration:
    """
    Main Azure integration class combining ACR and Azure SQL functionality
    """
    
    def __init__(self, config: Dict):
        """
        Initialize Azure Integration
        
        Args:
            config: Configuration dictionary with Azure settings
        """
        self.config = config
        
        # Initialize credential
        try:
            from azure.identity import DefaultAzureCredential
            credential = DefaultAzureCredential()
        except ImportError:
            logger.warning("Azure SDK not installed. Install with: pip install azure-identity azure-containerregistry")
            credential = None
        
        self.acr = ACRScanner(
            login_server=config.get("acr_login_server"),
            credential=credential
        )
        
        self.sql = AzureSQLConnection(
            server=config.get("sql_server"),
            database=config.get("sql_database"),
            username=config.get("sql_user"),
            password=config.get("sql_password"),
            port=config.get("sql_port", 1433)
        )
    
    def scan_acr_image(self, repository: str, image_tag: str) -> Dict:
        """
        Scan an ACR image using Trivy
        
        Args:
            repository: ACR repository name
            image_tag: Image tag to scan
            
        Returns:
            Scan result dictionary
        """
        import subprocess
        
        image_uri = self.acr.get_image_uri(repository, image_tag)
        logger.info(f"Scanning ACR image: {image_uri}")
        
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
        "acr_login_server": "myregistry.azurecr.io",
        "sql_server": "myserver.database.windows.net",
        "sql_database": "scanner_db",
        "sql_user": "scanner_user",
        "sql_password": "password",
        "sql_port": 1433
    }
    
    azure_integration = AzureIntegration(config)
    
    # Get repositories
    repos = azure_integration.acr.get_repositories()
    logger.info(f"Repositories: {repos}")
    
    # Get images from repository
    if repos:
        repo_name = repos[0]["name"]
        images = azure_integration.acr.get_images(repo_name)
        logger.info(f"Images in {repo_name}: {images}")
    
    # Create tables if needed
    azure_integration.sql.create_tables()
