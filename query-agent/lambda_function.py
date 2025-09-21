import os, json, math
from decimal import Decimal
import boto3

smr = boto3.client("sagemaker-runtime")
ddb = boto3.resource("dynamodb").Table(os.getenv("TABLE_NAME", "agentic-embeddings"))
lam = boto3.client("lambda")

ENDPOINT = os.getenv("EMBED_ENDPOINT")           # e.g., embeddings-c6i
SUMMARIZER_FN = os.getenv("SUMMARIZER_FN")       # e.g., summarizer-agent

def cosine(a, b):
    dot = sum(x*y for x, y in zip(a, b))
    na = math.sqrt(sum(x*x for x in a))
    nb = math.sqrt(sum(y*y for y in b))
    return dot / (na*nb + 1e-12)

def to_float_list(v):
    return [float(x) if isinstance(x, Decimal) else x for x in v]

def embed(text: str):
    payload = json.dumps({"text_inputs": [text], "mode": "embedding"})
    resp = smr.invoke_endpoint(
        EndpointName=ENDPOINT,
        ContentType="application/json",
        Body=payload,
    )
    data = json.loads(resp["Body"].read())
    if isinstance(data, list):
        return data[0]
    if isinstance(data, dict) and "embedding" in data:
        return data["embedding"]
    if isinstance(data, dict) and "vectors" in data:
        return data["vectors"]
    raise ValueError(f"Unexpected embedding response: {data}")

def fetch_doc_items(doc_id: str, limit=1000):
    items, last = [], None
    while True:
        params = {"FilterExpression": "doc_id = :d", "ExpressionAttributeValues": {":d": doc_id}}
        if last: params["ExclusiveStartKey"] = last
        res = ddb.scan(**params)
        items.extend(res.get("Items", []))
        last = res.get("LastEvaluatedKey")
        if not last or len(items) >= limit: break
    return items

def lambda_handler(event, context):
    # Expected body: {"doc_id": "s3://ai-agentic-bucket/TEST.txt", "question": "What does it say?", "top_k": 4}
    body = event.get("body") if isinstance(event, dict) else event
    if isinstance(body, str):
        body = json.loads(body or "{}")

    doc_id   = body.get("doc_id")
    question = body.get("question", "")
    top_k    = int(body.get("top_k", 4))

    if not doc_id or not question:
        return {"statusCode": 400, "body": json.dumps({"error": "doc_id and question required"})}

    # 1) Embed question
    qvec = embed(question)

    # 2) Retrieve candidate chunks from DynamoDB
    items = fetch_doc_items(doc_id)
    scored = []
    for it in items:
        vec = to_float_list(it["embedding"]) if "embedding" in it else to_float_list(it["vector"])
        score = cosine(qvec, vec)
        scored.append((score, it))
    scored.sort(key=lambda x: x[0], reverse=True)
    top = scored[:top_k]
    context_chunks = [t[1]["text"] for t in top]

    # 3) Call summarizer-agent (agentic step)
    summary_input = {
        "question": question,
        "context": "\n\n".join(context_chunks)
    }

    try:
        invoke = lam.invoke(
            FunctionName=SUMMARIZER_FN,
            InvocationType="RequestResponse",
            Payload=json.dumps(summary_input).encode("utf-8")
        )
        raw = invoke["Payload"].read()
        out = json.loads(raw) if raw else {}
    except Exception as e:
        out = {"answer": None, "error": f"summarizer invoke failed: {e}"}

    # 4) Return both matches + final answer
    return {
        "statusCode": 200,
        "body": json.dumps({
            "answer": out.get("answer"),
            "matches": [
                {"score": float(s), "chunk_id": int(it["chunk_id"]), "preview": it["text"]}
                for s, it in top
            ],
        })
    }