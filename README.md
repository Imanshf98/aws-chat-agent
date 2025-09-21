# AI-Powered AWS Chat Agent

# AI-Powered AWS Chat Agent (with Simple Agentic Workflow)

This project demonstrates a lightweight, serverless chat agent powered entirely by AWS services — no OpenAI API used. The system processes uploaded documents, generates embeddings, and supports real-time question-answering with context-aware responses. A basic summarization agent is included to explore multi-agent (agentic AI) workflows.

---

## 🧠 Overview

### Architecture:

1. **User uploads a `.txt` file** to an S3 bucket.
2. **process-documents-agent** Lambda is triggered:
   - Splits file into text chunks.
   - Sends each chunk to a **SageMaker-hosted embedding model** (`invoke_endpoint`) with `mode=embedding`.
   - Saves the resulting embeddings into **DynamoDB**.
3. **query-agent** Lambda:
   - Receives a question via API Gateway.
   - Retrieves relevant chunks via vector similarity (cosine similarity).
   - Sends best-matching context + question to **summarizer-agent**.
4. **summarizer-agent** Lambda:
   - Takes `{"question": ..., "context": ...}` and returns a concise answer.
   - Uses a locally simulated model or tiny LLM via SageMaker (depending on your setup).

---

## 🔧 Structure

```
aws-chat-agent/
├── query-agent/
│   ├── lambda_function.py           # Lambda function for querying the vector database
│   └── requirements.txt
├── summarizer-agent/
│   ├── lambda_function.py           # Lambda function for summarizing query + result
│   └── requirements.txt
├── process-documents-agent/
│   ├── lambda_function.py           # Lambda triggered on S3 upload to generate embeddings
│   └── requirements.txt
├── assets/                          # Screenshots or diagrams
├── .gitignore
└── README.md
```

---

## 🚀 AWS Services Used

- **S3**: For uploading user `.txt` files.
- **Lambda**: Three functions for:
  - document preprocessing & embedding (`process-documents-agent`)
  - answering questions (`query-agent`)
  - summarizing text (`summarizer-agent`)
- **API Gateway**: To expose `query-agent` for public HTTP requests.
- **SageMaker**: To host the LLM endpoint (for embedding and/or QA).
- **DynamoDB**: To store chunks + embeddings for retrieval.

---

## 💡 Components

- **process-documents-agent**: Triggered on new file uploads in S3. Reads text, sends to embedding model, saves results in DynamoDB. Implemented as an AWS Lambda.
- **query-agent**: Accepts a natural language query, retrieves relevant chunks from DynamoDB using vector similarity. Also an AWS Lambda function.
- **summarizer-agent**: Takes the query and retrieved content, returns a concise summary. Lambda function using OpenAI or similar LLM.

---

## 🚀 Deployment

Each folder contains a `lambda_function.py` and `requirements.txt` for independent packaging and deployment via AWS Lambda. You can zip each directory and deploy individually, or automate via CDK/Terraform.

---

## 📌 Notes

- Environment variables like `EMBED_ENDPOINT`, `TABLE_NAME` must be set in Lambda configuration.
- All `requirements.txt` files are colocated with their respective `lambda_function.py`.

---

## 🧠 Future Additions

- Agent chaining via Step Functions
- Feedback loop or memory
- UI or API Gateway for user-facing interaction

---
