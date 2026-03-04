import json
import boto3
from boto3.dynamodb.conditions import Key
from decimal import Decimal

dynamodb = boto3.resource("dynamodb")
TABLE_NAME = "MediGuardEvents"

# CORS headers (so S3 website can call this Lambda)
CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET,OPTIONS",
    "Access-Control-Allow-Headers": "*",
    "Content-Type": "application/json",
}

def decimal_default(obj):
    if isinstance(obj, Decimal):
        return int(obj) if obj % 1 == 0 else float(obj)
    raise TypeError

def lambda_handler(event, context):
    # Handle browser preflight (OPTIONS)
    method = (event.get("requestContext", {})
                  .get("http", {})
                  .get("method")) or event.get("httpMethod")

    if method == "OPTIONS":
        return {"statusCode": 204, "headers": CORS_HEADERS, "body": ""}

    # Normal GET
    table = dynamodb.Table(TABLE_NAME)

    device_id = "MediGuard_Thing"
    qs = event.get("queryStringParameters") or {}
    if qs.get("device_id"):
        device_id = qs["device_id"]

    resp = table.query(
        KeyConditionExpression=Key("device_id").eq(device_id),
        ScanIndexForward=False,  # newest first
        Limit=50
    )

    items = resp.get("Items", [])

    return {
        "statusCode": 200,
        "headers": CORS_HEADERS,
        "body": json.dumps(
            {"device_id": device_id, "count": len(items), "items": items},
            default=decimal_default
        )
    }
