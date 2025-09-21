import json
import boto3
import os

# AWS clients
s3 = boto3.client("s3")
sm = boto3.client("sagemaker-runtime")
ddb = boto3.client("dynamodb")

# Environment variables
ENDPOINT = os.environ["EMBED_ENDPOINT"]
TABLE = os.environ["TABLE_NAME"]

def lambda_handler(event, context):
    for record in event["Records"]:
        bucket = record["s3"]["bucket"]["name"]
        key = record["s3"]["object"]["key"]

        try:
            # Read file from S3
            response = s3.get_object(Bucket=bucket, Key=key)
            body = response["Body"].read().decode("utf-8")

            # Split into lines/chunks
            chunks = body.split("\n")

            for idx, chunk in enumerate(chunks):
                chunk = chunk.strip()
                if not chunk:
                    continue

                # Embedding payload
                payload = {
                    "text_inputs": [chunk],
                    "mode": "embedding"
                }

                # Call embedding endpoint
                sm_response = sm.invoke_endpoint(
                    EndpointName=ENDPOINT,
                    ContentType="application/json",
                    Body=json.dumps(payload)
                )

                result = json.loads(sm_response["Body"].read())

                # Support list or dict output
                if isinstance(result, list):
                    embedding = result[0]
                elif isinstance(result, dict) and "embedding" in result:
                    embedding = result["embedding"]
                else:
                    raise ValueError("Unexpected embedding output format")

                # Save to DynamoDB (✅ use correct keys/types)
                ddb.put_item(
                    TableName=TABLE,
                    Item={
                        "doc_id": {"S": key},                   # Partition Key - String
                        "chunk_id": {"N": str(idx)},            # Sort Key - Number
                        "text": {"S": chunk},
                        "embedding": {"S": json.dumps(embedding)}
                    }
                )

        except Exception as e:
            print(f"❌ Error processing file {key} or chunk {idx}: {e}")

    return {"statusCode": 200, "body": json.dumps("✅ Embedding completed successfully")}
