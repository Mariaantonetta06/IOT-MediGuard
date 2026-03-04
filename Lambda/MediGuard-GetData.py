import json
import os
import boto3
from decimal import Decimal
from boto3.dynamodb.conditions import Attr

dynamodb = boto3.resource("dynamodb")

TABLE_NAME = os.environ.get("TABLE_NAME", "MediGuardEvents")

def _to_jsonable(x):
    """Convert DynamoDB Decimals (and nested structures) into JSON-safe types."""
    if isinstance(x, Decimal):
        # Convert to int if it's whole, else float
        return int(x) if x % 1 == 0 else float(x)
    if isinstance(x, dict):
        return {k: _to_jsonable(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_to_jsonable(v) for v in x]
    return x

def _resp(status, body, origin="*"):
    return {
        "statusCode": status,
        "headers": {
            # ONE origin only. Do NOT also enable Function URL CORS.
            "Access-Control-Allow-Origin": origin,
            "Access-Control-Allow-Methods": "GET,OPTIONS",
            "Access-Control-Allow-Headers": "content-type",
            "Content-Type": "application/json"
        },
        "body": json.dumps(body)
    }

def lambda_handler(event, context):
    # Detect origin (optional). Using "*" is simplest for school labs.
    origin = "*"
    try:
        hdrs = event.get("headers") or {}
        if isinstance(hdrs, dict):
            origin = hdrs.get("origin") or hdrs.get("Origin") or "*"
    except:
        origin = "*"

    # Handle CORS preflight
    method = None
    try:
        method = (event.get("requestContext", {})
                     .get("http", {})
                     .get("method"))
    except:
        method = None

    if method == "OPTIONS":
        return _resp(204, {"ok": True}, origin="*")

    # Read query string
    qs = event.get("queryStringParameters") or {}
    device_id = (qs.get("device_id") or "").strip()
    limit_str = (qs.get("limit") or "").strip()

    if not device_id:
        return _resp(400, {"error": "Missing required query param: device_id"}, origin="*")

    limit = 200
    if limit_str.isdigit():
        limit = max(1, min(int(limit_str), 1000))

    table = dynamodb.Table(TABLE_NAME)

    # We will Scan + Filter (works even if your table PK is not device_id)
    # NOTE: For production, Query is better, but Scan is fine for your project size.
    items = []
    try:
        fe = Attr("device_id").eq(device_id)

        resp = table.scan(
            FilterExpression=fe,
            ProjectionExpression="#d,#e,#t,#v",
            ExpressionAttributeNames={
                "#d": "device_id",
                "#e": "event",
                "#t": "timestamp",
                "#v": "value"
            }
        )

        items.extend(resp.get("Items", []))

        while "LastEvaluatedKey" in resp and len(items) < limit:
            resp = table.scan(
                FilterExpression=fe,
                ExclusiveStartKey=resp["LastEvaluatedKey"],
                ProjectionExpression="#d,#e,#t,#v",
                ExpressionAttributeNames={
                    "#d": "device_id",
                    "#e": "event",
                    "#t": "timestamp",
                    "#v": "value"
                }
            )
            items.extend(resp.get("Items", []))

        # Sort newest first
        items = sorted(items, key=lambda x: int(x.get("timestamp", 0)), reverse=True)
        items = items[:limit]

        out = {
            "device_id": device_id,
            "count": len(items),
            "items": _to_jsonable(items)
        }
        return _resp(200, out, origin="*")

    except Exception as e:
        return _resp(
            500,
            {"error": str(e), "hint": "Check TABLE_NAME and that DynamoDB table exists in same region."},
            origin="*"
        )
