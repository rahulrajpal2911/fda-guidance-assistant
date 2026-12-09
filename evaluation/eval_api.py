"""fda-eval: run evaluation against the deployed API endpoint.

Usage:
    python eval_api.py \\
        --questions questions_30.csv \\
        --scores-out scores_api_k5.csv \\
        --api-base https://xxxx.execute-api.ap-south-1.amazonaws.com/prod \\
        --token <COGNITO_ID_TOKEN>
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path
from typing import Any

import urllib.request
import urllib.error


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run evaluation against deployed API")
    p.add_argument("--questions", required=True)
    p.add_argument("--scores-out", required=True)
    p.add_argument("--api-base", required=True)
    p.add_argument("--token", required=True, help="Cognito ID token")
    p.add_argument("--top-k-label", default="api", help="Label for top_k column")
    return p.parse_args()


def ask(api_base: str, token: str, question: str) -> dict[str, Any]:
    url = f"{api_base.rstrip('/')}/ask"
    data = json.dumps({"question": question}).encode()
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json", "Authorization": token},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=35) as resp:
        return json.loads(resp.read().decode())  # type: ignore[no-any-return]


def main() -> None:
    args = _parse_args()
    questions_path = Path(args.questions)

    with questions_path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    output_rows: list[dict[str, Any]] = []
    for i, row in enumerate(rows, start=1):
        qid = row.get("id", str(i))
        question = row.get("question", "")
        expected_scope = row.get("scope", "in-scope")
        print(f"[{i}/{len(rows)}] {qid}: {question[:60]}…")

        t0 = time.monotonic()
        try:
            result = ask(args.api_base, args.token, question)
            error_msg = ""
        except urllib.error.URLError as exc:
            result = {"answer": "", "refused": True, "sources": [], "usage": {}}
            error_msg = str(exc)
            print(f"  ERROR: {exc}", file=sys.stderr)
        latency_ms = int((time.monotonic() - t0) * 1000)

        output_rows.append(
            {
                "id": qid,
                "question": question,
                "expected_scope": expected_scope,
                "answer": result.get("answer", ""),
                "refused": result.get("refused", False),
                "sources": json.dumps([s.get("title", "") for s in result.get("sources", [])]),
                "input_tokens": result.get("usage", {}).get("input_tokens", 0),
                "output_tokens": result.get("usage", {}).get("output_tokens", 0),
                "latency_ms": latency_ms,
                "top_k": args.top_k_label,
                "error": error_msg,
                "correctness": "",
                "citation_ok": "",
            }
        )

    out_path = Path(args.scores_out)
    with out_path.open("w", newline="", encoding="utf-8") as f:
        fieldnames = list(output_rows[0].keys()) if output_rows else []
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(output_rows)

    print(f"\nDone. Scores written to: {out_path}")


if __name__ == "__main__":
    main()
