import azure.functions as func
import json
import logging
import os
from datetime import datetime
from azure.storage.blob import BlobServiceClient
from azure.servicebus import ServiceBusClient

def main(req: func.HttpRequest) -> func.HttpResponse:
    """
    Azure Function to trigger container scans
    """
    try:
        image_name = req.params.get('image_name')
        if not image_name:
            try:
                req_body = req.get_json()
                image_name = req_body.get('image_name')
            except ValueError:
                pass
        
        if not image_name:
            return func.HttpResponse(
                json.dumps({'error': 'image_name is required'}),
                status_code=400,
                mimetype='application/json'
            )
        
        # Send to Service Bus queue
        connection_string = os.environ.get('SERVICE_BUS_CONNECTION_STRING')
        queue_name = os.environ.get('SCAN_QUEUE_NAME')
        
        servicebus_client = ServiceBusClient.from_connection_string(connection_string)
        with servicebus_client:
            sender = servicebus_client.get_queue_sender(queue_name=queue_name)
            message = {
                'image_name': image_name,
                'timestamp': str(datetime.utcnow())
            }
            sender.send_messages(json.dumps(message))
        
        return func.HttpResponse(
            json.dumps({'message': 'Scan triggered successfully'}),
            status_code=200,
            mimetype='application/json'
        )
    except Exception as e:
        logging.error(f"Error: {str(e)}")
        return func.HttpResponse(
            json.dumps({'error': str(e)}),
            status_code=500,
            mimetype='application/json'
        )

