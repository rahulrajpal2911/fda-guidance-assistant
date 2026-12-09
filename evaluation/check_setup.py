"""One-off pre-flight check before the k=3 / k=5 runs (costs well under 1 US cent).

Checks three things the evaluation depends on:
  1. The knowledge base returns passages, and what the scores look like
     against the 0.40 threshold used by eval_local.py.
  2. Whether the page-number metadata key is present on chunks.
  3. Whether the chosen model or inference profile ID works with Converse.

Usage (PowerShell, from the evaluation folder):
    ..\\backend\\.venv\\Scripts\\python.exe check_setup.py --kb-id <KB_ID> --model-id <MODEL_ID>
"""

from __future__ import annotations

import argparse

import boto3

PAGE_KEY = "x-amz-bedrock-kb-document-page-number"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--kb-id", required=True)
    p.add_argument("--model-id", default="in.anthropic.claude-haiku-5-5")
    p.add_argument("--region", default="ap-south-1")
    p.add_argument(
        "--question",
        default="What are the three stages of process validation?",
    )
    args = p.parse_args()

    agent = boto3.client("bedrock-agent-runtime", region_name=args.region)
    resp = agent.retrieve(
        knowledgeBaseId=args.kb_id,
        retrievalQuery={"text": args.question},
        retrievalConfiguration={"vectorSearchConfiguration": {"numberOfResults": 5}},
    )
    results = resp.get("retrievalResults", [])
    print(f"Retrieved {len(results)} passages for: {args.question}")
    for i, r in enumerate(results, start=1):
        meta = r.get("metadata", {})
        uri = r.get("location", {}).get("s3Location", {}).get("uri", "?")
        print(
            f"  {i}. score={r.get('score')}  page={meta.get(PAGE_KEY, 'MISSING')}  "
            f"file={uri.rsplit('/', 1)[-1]}"
        )
    print("  metadata keys on first result:", sorted(results[0].get("metadata", {})) if results else "n/a")

    runtime = boto3.client("bedrock-runtime", region_name=args.region)
    out = runtime.converse(
        modelId=args.model_id,
        messages=[{"role": "user", "content": [{"text": "Reply with the single word OK."}]}],
        inferenceConfig={"maxTokens": 5, "temperature": 0.0},
    )
    print("Model reply:", out["output"]["message"]["content"][0]["text"].strip())
    print("Model ID works:", args.model_id)


if __name__ == "__main__":
    main()
