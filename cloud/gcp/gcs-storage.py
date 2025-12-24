"""
GCS integration for storing scan results
"""
from google.cloud import storage
import json
from datetime import datetime
from typing import Dict, Any

class GCSStorage:
    def __init__(self, bucket_name: str, project_id: str = None):
        self.bucket_name = bucket_name
        self.storage_client = storage.Client(project=project_id)
        self.bucket = self.storage_client.bucket(bucket_name)
    
    def upload_scan_result(self, scan_id: int, scan_data: Dict[Any, Any]) -> str:
        """
        Upload scan result to GCS
        Returns: GCS blob name
        """
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        blob_name = f"scans/{scan_id}/{timestamp}_result.json"
        
        blob = self.bucket.blob(blob_name)
        blob.upload_from_string(
            json.dumps(scan_data, indent=2),
            content_type='application/json'
        )
        
        return blob_name
    
    def upload_report(self, scan_id: int, report_content: str, format: str = 'html') -> str:
        """
        Upload scan report to GCS
        Returns: GCS blob name
        """
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        blob_name = f"reports/{scan_id}/{timestamp}_report.{format}"
        content_type = 'text/html' if format == 'html' else 'application/pdf'
        
        blob = self.bucket.blob(blob_name)
        blob.upload_from_string(report_content, content_type=content_type)
        
        return blob_name
    
    def get_scan_result(self, scan_id: int) -> Dict[Any, Any]:
        """Retrieve latest scan result from GCS"""
        prefix = f"scans/{scan_id}/"
        blobs = self.bucket.list_blobs(prefix=prefix)
        
        # Get the latest blob
        blob_list = list(blobs)
        if not blob_list:
            return None
        
        latest_blob = max(blob_list, key=lambda x: x.time_created)
        content = latest_blob.download_as_text()
        
        return json.loads(content)

