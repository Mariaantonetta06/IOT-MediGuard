import json
import boto3
import time

dynamodb = boto3.resource("dynamodb")
sns = boto3.client("sns")

TABLE_NAME = "MediGuardEvents"
SNS_TOPIC_ARN = "arn:aws:sns:us-east-1:996442017944:MediGuardAlerts"

# events that should trigger caregiver alerts
ALERT_EVENTS = {"missed_dose", "dose_missed", "missed", "late_dose", "dose_late"}

def lambda_handler(event, context):
    print("Event received:", event)

    table = dynamodb.Table(TABLE_NAME)

    # accept BOTH key styles: device_id (your JSON) or device (older code)
    device_id = (
        event.get("device_id")
        or event.get("device")
        or "unknown"
    )

    event_type = (
        event.get("event")
        or event.get("event_type")
        or "unknown"
    )

    # value might be int/float/string - store as-is if possible
    value = event.get("value", 0)

    # if sender provides timestamp, use it; otherwise use now
    ts = event.get("timestamp")
    try:
        timestamp = int(ts) if ts is not None else int(time.time())
    except:
        timestamp = int(time.time())

    # store in DynamoDB (partition key = device_id, sort key = timestamp)
    table.put_item(
        Item={
            "device_id": str(device_id),
            "timestamp": int(timestamp),
            "event": str(event_type),
            "value": value,
        }
    )

    # alert if missed/late dose
    if str(event_type).lower() in ALERT_EVENTS:
        sns.publish(
            TopicArn=SNS_TOPIC_ARN,
            Subject="MediGuard Alert",
            Message=f"Device {device_id} event: {event_type} at {timestamp}",
        )

    return {"status": "ok"}
