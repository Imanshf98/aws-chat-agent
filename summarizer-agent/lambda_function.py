import json

def lambda_handler(event, context):
    question = event.get("question", "")
    context_text = event.get("context", "")

    # Simple summarizer mock (you can later replace with OpenAI or Bedrock)
    answer = f"Q: {question}\nA (from context): {context_text[:300]}..."

    return {
        "statusCode": 200,
        "body": json.dumps({"answer": answer})
    }