"""
S3 integration for storing scan results
"""
import boto3
import json
from datetime import datetime
from typing import Dict, Any

class S3Storage:
    def __init__(self, bucket_name: str, region: str = 'us-east-1'):
        self.bucket_name = bucket_name
        self.s3_client = boto3.client('s3', region_name=region)
    
    def upload_scan_result(self, scan_id: int, scan_data: Dict[Any, Any]) -> str:
        """
        Upload scan result to S3
        Returns: S3 object key
        """
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        key = f"scans/{scan_id}/{timestamp}_result.json"
        
        self.s3_client.put_object(
            Bucket=self.bucket_name,
            Key=key,
            Body=json.dumps(scan_data, indent=2),
            ContentType='application/json'
        )
        
        return key
    
    def upload_report(self, scan_id: int, report_content: str, format: str = 'html') -> str:
        """
        Upload scan report to S3
        Returns: S3 object key
        """
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        key = f"reports/{scan_id}/{timestamp}_report.{format}"
        content_type = 'text/html' if format == 'html' else 'application/pdf'
        
        self.s3_client.put_object(
            Bucket=self.bucket_name,
            Key=key,
            Body=report_content,
            ContentType=content_type
        )
        
        return key
    
    def get_scan_result(self, scan_id: int) -> Dict[Any, Any]:
        """Retrieve scan result from S3"""
        # List objects for this scan
        prefix = f"scans/{scan_id}/"
        response = self.s3_client.list_objects_v2(
            Bucket=self.bucket_name,
            Prefix=prefix
        )
        
        if 'Contents' not in response:
            return None
        
        # Get the latest result
        latest_key = sorted(response['Contents'], key=lambda x: x['LastModified'])[-1]['Key']
        obj = self.s3_client.get_object(Bucket=self.bucket_name, Key=latest_key)
        
        return json.loads(obj['Body'].read())

