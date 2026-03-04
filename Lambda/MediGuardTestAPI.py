import json

def lambda_handler(event, context):
    return {
        "statusCode": 200,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*"
        },
        "body": json.dumps({
            "device_id": "MediGuard_Thing",
            "count": 3,
            "items": [
                {"timestamp": 1707043200, "device_id": "MediGuard_Thing", "event": "dose_taken", "value": 1},
                {"timestamp": 1707044100, "device_id": "MediGuard_Thing", "event": "dose_taken", "value": 1},
                {"timestamp": 1707045000, "device_id": "MediGuard_Thing", "event": "dose_missed", "value": 0}
            ]
        })
    }