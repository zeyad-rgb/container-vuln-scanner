import json
import boto3
import os
from datetime import datetime

s3_client = boto3.client('s3')
sqs_client = boto3.client('sqs')

SCAN_QUEUE_URL = os.environ.get('SCAN_QUEUE_URL')
S3_BUCKET = os.environ.get('S3_BUCKET')

def lambda_handler(event, context):
    """
    AWS Lambda function to trigger container scans
    """
    try:
        # Extract image name from event
        if 'Records' in event:
            # SQS event
            for record in event['Records']:
                body = json.loads(record['body'])
                image_name = body.get('image_name')
                trigger_scan(image_name)
        else:
            # Direct invocation
            image_name = event.get('image_name')
            if not image_name:
                return {
                    'statusCode': 400,
                    'body': json.dumps({'error': 'image_name is required'})
                }
            trigger_scan(image_name)
        
        return {
            'statusCode': 200,
            'body': json.dumps({'message': 'Scan triggered successfully'})
        }
    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }

def trigger_scan(image_name: str):
    """Send scan request to SQS queue"""
    message = {
        'image_name': image_name,
        'timestamp': str(datetime.utcnow())
    }
    
    sqs_client.send_message(
        QueueUrl=SCAN_QUEUE_URL,
        MessageBody=json.dumps(message)
    )

