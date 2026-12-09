"""fda-eval-local: run evaluation against Bedrock directly (fast path).

Usage:
    python eval_local.py \\
        --questions questions_30.csv \\
        --scores-out scores_k5.csv \\
        --top-k 5 \\
        --kb-id <KNOWLEDGE_BASE_ID>
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path
from typing import Any

import boto3

# Reuse backend pipeline code
sys.path.insert(0, str(Path(__file__).parent.parent / "backend" / "src"))

from fda_assistant.config import Config
from fda_assistant.pipeline import run


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run local evaluation against Bedrock KB")
    p.add_argument("--questions", required=True, help="Path to questions CSV")
    p.add_argument("--scores-out", required=True, help="Path for output scores CSV")
    p.add_argument("--top-k", type=int, default=5)
    p.add_argument("--kb-id", required=True)
    p.add_argument("--score-threshold", type=float, default=0.40)
    p.add_argument(
        "--model-id",
        default="in.anthropic.claude-haiku-5-5",
        help="Bedrock model or inference profile ID (the evaluation used apac.amazon.nova-lite-v1:0)",
    )
    p.add_argument("--region", default="ap-south-1")
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    region: str = args.region

    agent_client = boto3.client("bedrock-agent-runtime", region_name=region)
    bedrock_client = boto3.client("bedrock-runtime", region_name=region)

    cfg = Config()
    cfg.kb_id = args.kb_id
    cfg.top_k = args.top_k
    cfg.score_threshold = args.score_threshold
    cfg.claude_model_id = args.model_id
    cfg.region = region
    cfg.log_bucket = ""  # no logging in eval mode

    questions_path = Path(args.questions)
    if not questions_path.exists():
        print(f"ERROR: questions file not found: {questions_path}", file=sys.stderr)
        sys.exit(1)

    rows: list[dict[str, Any]] = []
    with questions_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(dict(row))

    output_rows: list[dict[str, Any]] = []
    for i, row in enumerate(rows, start=1):
        qid: str = row.get("id", str(i))
        question: str = row.get("question", "")
        expected_scope: str = row.get("scope", "in-scope")  # in-scope | out-of-scope | adversarial

        print(f"[{i}/{len(rows)}] {qid}: {question[:60]}…")

        t0 = time.monotonic()
        result = run(question, agent_client, bedrock_client, cfg)
        latency_ms = int((time.monotonic() - t0) * 1000)

        output_rows.append(
            {
                "id": qid,
                "question": question,
                "expected_scope": expected_scope,
                "answer": result.answer,
                "refused": result.refused,
                "refusal_reason": result.refusal_reason,
                "sources": json.dumps([s.source_title for s in result.sources]),
                "input_tokens": result.input_tokens,
                "output_tokens": result.output_tokens,
                "latency_ms": latency_ms,
                "top_k": cfg.top_k,
                # Scoring columns, left blank for scoring later
                "correctness": "",   # 0 = wrong, 1 = partial, 2 = correct
                "citation_ok": "",   # 0 = missing/wrong, 1 = correct
            }
        )

    out_path = Path(args.scores_out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(output_rows[0].keys()) if output_rows else []
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(output_rows)

    total_in = sum(r["input_tokens"] for r in output_rows)
    total_out = sum(r["output_tokens"] for r in output_rows)
    refused_count = sum(1 for r in output_rows if r["refused"])
    print(f"\nDone. {len(output_rows)} questions, {refused_count} refused.")
    print(f"Tokens: {total_in} in / {total_out} out")
    print(f"Scores written to: {out_path}")
    print("\nNext: open the CSV and fill in correctness (0/1/2) and citation_ok (0/1) for each row.")
    print("Then run: python stats.py --scores scores_k3.csv scores_k5.csv")


if __name__ == "__main__":
    main()
