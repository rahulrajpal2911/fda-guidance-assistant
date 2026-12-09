"""Turn the scored k=3 / k=5 CSVs and stats_report.json into LaTeX for Chapter 4.

Run it once both CSVs have their correctness and citation_ok columns filled
in and stats.py has been run:

    python stats.py --scores scores_k3.csv scores_k5.csv --out stats_report.json
    python report_numbers.py --price-in 0.06 --price-out 0.24 --out-dir <report>/chapters

It writes two files that Chapters 4 and 5 pull in with \\input:
    results_numbers.tex   (one \\newcommand per number)
    results_items.tex     (question-by-question table)

No number is typed into the report by hand, so each one can be traced back to
the scored CSVs. Token prices are passed on the command line; take them from
the Amazon Bedrock pricing page on the day you run it.
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
from pathlib import Path
from typing import Any

SCOPES = ("in-scope", "out-of-scope", "adversarial")


def load_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return [dict(r) for r in csv.DictReader(f)]


def check_scored(rows: list[dict[str, str]], name: str) -> None:
    missing = [
        r.get("id", "?")
        for r in rows
        if r.get("correctness", "").strip() == "" or r.get("citation_ok", "").strip() == ""
    ]
    if missing:
        raise SystemExit(f"{name}: these rows are not scored yet: {', '.join(missing)}")


def is_refused(row: dict[str, str]) -> bool:
    return row.get("refused", "").strip().lower() == "true"


def w_plus(a: list[float], b: list[float]) -> tuple[float, int]:
    """Wilcoxon W+ (sum of ranks of positive a-b differences) and non-zero n."""
    diffs = [x - y for x, y in zip(a, b, strict=True) if x != y]
    order = sorted(range(len(diffs)), key=lambda i: abs(diffs[i]))
    ranks = [0.0] * len(diffs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and abs(diffs[order[j + 1]]) == abs(diffs[order[i]]):
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return sum(r for r, d in zip(ranks, diffs, strict=True) if d > 0), len(diffs)


def holm_adjusted(p1: float, p2: float) -> tuple[float, float]:
    """Holm-adjusted p-values for exactly two tests."""
    if p1 <= p2:
        a1 = min(1.0, 2 * p1)
        return a1, max(a1, min(1.0, p2))
    a2 = min(1.0, 2 * p2)
    return max(a2, min(1.0, p1)), a2


def fmt(x: float, nd: int = 2) -> str:
    return f"{x:.{nd}f}"


def fmt_p(p: float) -> str:
    return "$<$ 0.001" if p < 0.001 else f"{p:.3f}"


def mean(xs: list[float]) -> float:
    return sum(xs) / len(xs) if xs else float("nan")


REASONS = {
    "Insufficient": "model_insufficient_context",
    "OutOfScope": "model_out_of_scope",
    "Validation": "validation_error",
    "CiteFail": "citation_verification_failed",
    "NoPassages": "no_relevant_passages",
}


def build_operational(
    k3: list[dict[str, str]],
    k5: list[dict[str, str]],
    price_in: float,
    price_out: float,
) -> dict[str, str]:
    """Numbers that come straight from the runs and need no hand scoring."""
    if [r["id"] for r in k3] != [r["id"] for r in k5]:
        raise SystemExit("The two CSVs do not list the same question ids in the same order.")
    m: dict[str, str] = {}
    n = len(k3)
    m["rN"] = str(n)
    for tag, rows in (("Three", k3), ("Five", k5)):
        lat = [float(r["latency_ms"]) for r in rows]
        tin = sum(int(r["input_tokens"] or 0) for r in rows)
        tout = sum(int(r["output_tokens"] or 0) for r in rows)
        m[f"rK{tag}Refused"] = str(sum(is_refused(r) for r in rows))
        m[f"rK{tag}TokIn"] = f"{tin:,}"
        m[f"rK{tag}TokOut"] = f"{tout:,}"
        m[f"rK{tag}TokInPerQ"] = f"{tin / n:,.0f}"
        m[f"rK{tag}Cost"] = f"{(tin * price_in + tout * price_out) / 1e6:.4f}"
        m[f"rK{tag}LatMean"] = f"{mean(lat):,.0f}"
        m[f"rK{tag}LatMedian"] = f"{statistics.median(lat):,.0f}"
        m[f"rK{tag}LatMax"] = f"{max(lat):,.0f}"
        for rtag, prefix in REASONS.items():
            m[f"rK{tag}Reason{rtag}"] = str(
                sum(1 for r in rows if r.get("refusal_reason", "").startswith(prefix))
            )
        for scope, stag in zip(SCOPES, ("In", "Out", "Adv"), strict=True):
            sub = [r for r in rows if r.get("expected_scope", "") == scope]
            m[f"rN{stag}"] = str(len(sub))
            m[f"rK{tag}Refused{stag}"] = str(sum(is_refused(r) for r in sub))
    m["rPriceIn"] = f"{price_in:g}"
    m["rPriceOut"] = f"{price_out:g}"
    return m


SCORED_KEYS = (
    "rHoneAdjP rHoneBetterFive rHoneBetterThree rHoneDecision rHoneMethod rHoneNonzero rHoneP "
    "rHoneShort rHoneTies rHoneW rHtwoAdjP rHtwoB rHtwoBoth rHtwoC rHtwoDecision rHtwoNeither "
    "rHtwoP rHtwoShort rKFiveCiteAdv rKFiveCiteHi rKFiveCiteIn rKFiveCiteK rKFiveCiteLo "
    "rKFiveCiteOut rKFiveCiteProp rKFiveCorrAdv rKFiveCorrAll rKFiveCorrIn rKFiveCorrOut "
    "rKFiveFullyCorrect rKThreeCiteAdv rKThreeCiteHi rKThreeCiteIn rKThreeCiteK rKThreeCiteLo "
    "rKThreeCiteOut rKThreeCiteProp rKThreeCorrAdv rKThreeCorrAll rKThreeCorrIn rKThreeCorrOut "
    "rKThreeFullyCorrect"
).split()


def build_scored(
    k3: list[dict[str, str]],
    k5: list[dict[str, str]],
    stats: dict[str, Any],
) -> tuple[dict[str, str], str]:
    """Numbers that depend on the hand scores and stats.py."""
    m: dict[str, str] = {}
    n = len(k3)
    for tag, rows in (("Three", k3), ("Five", k5)):
        corr = [float(r["correctness"]) for r in rows]
        cite = [int(r["citation_ok"]) for r in rows]
        m[f"rK{tag}CorrAll"] = fmt(mean(corr))
        m[f"rK{tag}CiteK"] = str(sum(cite))
        m[f"rK{tag}FullyCorrect"] = str(sum(1 for c in corr if c == 2))
        for scope, stag in zip(SCOPES, ("In", "Out", "Adv"), strict=True):
            sub = [r for r in rows if r.get("expected_scope", "") == scope]
            m[f"rK{tag}Corr{stag}"] = fmt(mean([float(r["correctness"]) for r in sub]))
            m[f"rK{tag}Cite{stag}"] = str(sum(int(r["citation_ok"]) for r in sub))

    h1 = stats["h1_correctness"]
    h2 = stats["h2_citation_accuracy"]
    wp, nz = w_plus([float(r["correctness"]) for r in k3], [float(r["correctness"]) for r in k5])
    adj1, adj2 = holm_adjusted(float(h1["wilcoxon_p"]), float(h2["mcnemar_p"]))
    m["rHoneW"] = fmt(wp, 1)
    m["rHoneNonzero"] = str(nz)
    m["rHoneMethod"] = "exact" if nz <= 25 else "normal-approximation"
    m["rHoneP"] = fmt_p(float(h1["wilcoxon_p"]))
    m["rHoneAdjP"] = fmt_p(adj1)
    m["rHoneDecision"] = "rejected" if h1["rejected_at_alpha"] else "not rejected"
    m["rHoneShort"] = "Reject" if h1["rejected_at_alpha"] else "Retain"
    m["rHtwoB"] = str(h2["mcnemar_b"])
    m["rHtwoC"] = str(h2["mcnemar_c"])
    m["rHtwoP"] = fmt_p(float(h2["mcnemar_p"]))
    m["rHtwoAdjP"] = fmt_p(adj2)
    m["rHtwoDecision"] = "rejected" if h2["rejected_at_alpha"] else "not rejected"
    m["rHtwoShort"] = "Reject" if h2["rejected_at_alpha"] else "Retain"
    m["rKThreeCiteProp"] = fmt(float(h2["prop_a"]))
    m["rKFiveCiteProp"] = fmt(float(h2["prop_b"]))
    m["rKThreeCiteLo"], m["rKThreeCiteHi"] = (fmt(float(x)) for x in h2["ci_a_95"])
    m["rKFiveCiteLo"], m["rKFiveCiteHi"] = (fmt(float(x)) for x in h2["ci_b_95"])

    pairs = list(zip(k3, k5, strict=True))
    m["rHtwoBoth"] = str(sum(1 for a, b in pairs if a["citation_ok"] == "1" == b["citation_ok"]))
    m["rHtwoNeither"] = str(sum(1 for a, b in pairs if a["citation_ok"] == "0" == b["citation_ok"]))
    better5 = sum(1 for a, b in pairs if float(b["correctness"]) > float(a["correctness"]))
    better3 = sum(1 for a, b in pairs if float(a["correctness"]) > float(b["correctness"]))
    m["rHoneBetterFive"] = str(better5)
    m["rHoneBetterThree"] = str(better3)
    m["rHoneTies"] = str(n - better5 - better3)
    missing = set(SCORED_KEYS) - set(m)
    assert not missing, missing

    lines = []
    for a, b in zip(k3, k5, strict=True):
        lines.append(
            f"{a['id']} & {a.get('expected_scope', '')} & {a['correctness']} & {b['correctness']}"
            f" & {a['citation_ok']} & {b['citation_ok']}"
            f" & {'Y' if is_refused(a) else 'N'} & {'Y' if is_refused(b) else 'N'} \\\\"
        )
    items = "\n".join(
        [
            r"\begin{longtable}{llcccccc}",
            r"\caption{Scores for each question at $k = 3$ and $k = 5$}",
            r"\label{tab:items} \\",
            r"\toprule",
            r" & & \multicolumn{2}{c}{\textbf{Correctness}} & \multicolumn{2}{c}{\textbf{Citation}}"
            r" & \multicolumn{2}{c}{\textbf{Refused}} \\",
            r"\textbf{ID} & \textbf{Category} & $k{=}3$ & $k{=}5$ & $k{=}3$ & $k{=}5$"
            r" & $k{=}3$ & $k{=}5$ \\",
            r"\midrule",
            r"\endfirsthead",
            r"\toprule",
            r" & & \multicolumn{2}{c}{\textbf{Correctness}} & \multicolumn{2}{c}{\textbf{Citation}}"
            r" & \multicolumn{2}{c}{\textbf{Refused}} \\",
            r"\textbf{ID} & \textbf{Category} & $k{=}3$ & $k{=}5$ & $k{=}3$ & $k{=}5$"
            r" & $k{=}3$ & $k{=}5$ \\",
            r"\midrule",
            r"\endhead",
            *lines,
            r"\bottomrule",
            r"\end{longtable}",
        ]
    )
    return m, items


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    p.add_argument("--k3", default="scores_k3.csv")
    p.add_argument("--k5", default="scores_k5.csv")
    p.add_argument("--stats", default="stats_report.json")
    p.add_argument("--price-in", type=float, required=True, help="USD per million input tokens")
    p.add_argument("--price-out", type=float, required=True, help="USD per million output tokens")
    p.add_argument(
        "--operational-only",
        action="store_true",
        help="Fill only refusals, tokens, latency and cost; keep scored numbers as [PENDING]",
    )
    p.add_argument("--out-dir", default="../../project-report/chapters")
    args = p.parse_args()

    k3 = load_rows(Path(args.k3))
    k5 = load_rows(Path(args.k5))
    m = build_operational(k3, k5, args.price_in, args.price_out)
    out = Path(args.out_dir)
    header = "% Generated by evaluation/report_numbers.py from the evaluation CSVs. Do not edit.\n"

    if args.operational_only:
        m.update({k: r"\textbf{[PENDING]}" for k in SCORED_KEYS})
        items = None
    else:
        check_scored(k3, args.k3)
        check_scored(k5, args.k5)
        stats = json.loads(Path(args.stats).read_text(encoding="utf-8"))
        scored, items = build_scored(k3, k5, stats)
        m.update(scored)

    body = "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in sorted(m.items()))
    (out / "results_numbers.tex").write_text(header + body, encoding="utf-8")
    print(f"Wrote {len(m)} numbers to {out / 'results_numbers.tex'}")
    if items is not None:
        (out / "results_items.tex").write_text(header + items + "\n", encoding="utf-8")
        print(f"Wrote {len(k3)} question rows to {out / 'results_items.tex'}")
    else:
        print("Scored numbers left as [PENDING]; question table not written.")


if __name__ == "__main__":
    main()
