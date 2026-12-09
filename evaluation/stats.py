"""Compute paired statistics for the evaluation (H1 and H2).

Usage:
    python stats.py --scores scores_k3.csv scores_k5.csv --alpha 0.05

Outputs a JSON report and prints a human-readable summary.

H1: Correctness (0-2) differs between k=3 and k=5 (Wilcoxon signed-rank).
H2: Citation accuracy (0/1) differs (exact McNemar, two-tailed).
Holm-Bonferroni correction applied across the two tests.
Clopper-Pearson 95% CI computed for each condition's citation accuracy.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path
from typing import NamedTuple


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

class Row(NamedTuple):
    qid: str
    correctness: float
    citation_ok: int
    top_k: int
    refused: bool


def load_scores(path: Path) -> list[Row]:
    rows: list[Row] = []
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            corr_raw = row.get("correctness", "").strip()
            cite_raw = row.get("citation_ok", "").strip()
            if corr_raw == "" or cite_raw == "":
                print(
                    f"WARNING: row {row.get('id', '?')} has empty scores, skipped",
                    file=sys.stderr,
                )
                continue
            rows.append(
                Row(
                    qid=row.get("id", ""),
                    correctness=float(corr_raw),
                    citation_ok=int(cite_raw),
                    top_k=int(row.get("top_k", "0")),
                    refused=row.get("refused", "False").lower() == "true",
                )
            )
    return rows


# ---------------------------------------------------------------------------
# Wilcoxon signed-rank test (exact for n <= 25, asymptotic otherwise)
# ---------------------------------------------------------------------------

def _sign_rank_exact(diffs: list[float]) -> float:
    """Return two-tailed p-value using exact distribution."""
    nonzero = [d for d in diffs if d != 0]
    n = len(nonzero)
    if n == 0:
        return 1.0

    abs_sorted = sorted(range(n), key=lambda i: abs(nonzero[i]))
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j < n - 1 and abs(nonzero[abs_sorted[j]]) == abs(nonzero[abs_sorted[j + 1]]):
            j += 1
        avg_rank = (i + j) / 2 + 1
        for k in range(i, j + 1):
            ranks[abs_sorted[k]] = avg_rank
        i = j + 1

    w_plus = sum(ranks[k] for k in range(n) if nonzero[k] > 0)
    rank_sum = n * (n + 1) / 2
    # Two-sided: use the smaller of W+ and W- so the p-value does not depend on
    # which sample is passed first (W+ = 0 previously made every subset count).
    w_small = min(w_plus, rank_sum - w_plus)

    # Enumerate all 2^n subsets to get exact distribution
    total = 2 ** n
    count_extreme = 0
    eps = 1e-9
    for mask in range(total):
        w = sum(ranks[k] for k in range(n) if mask & (1 << k))
        if w <= w_small + eps or w >= rank_sum - w_small - eps:
            count_extreme += 1

    return min(count_extreme / total, 1.0)


def _wilcoxon_asymptotic(diffs: list[float]) -> float:
    """Normal approximation for n > 25."""
    nonzero = [d for d in diffs if d != 0]
    n = len(nonzero)
    if n == 0:
        return 1.0

    abs_sorted = sorted(range(n), key=lambda i: abs(nonzero[i]))
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j < n - 1 and abs(nonzero[abs_sorted[j]]) == abs(nonzero[abs_sorted[j + 1]]):
            j += 1
        avg_rank = (i + j) / 2 + 1
        for k in range(i, j + 1):
            ranks[abs_sorted[k]] = avg_rank
        i = j + 1

    w_plus = sum(ranks[k] for k in range(n) if nonzero[k] > 0)
    mu = n * (n + 1) / 4
    sigma = math.sqrt(n * (n + 1) * (2 * n + 1) / 24)
    z = (w_plus - mu) / sigma
    # Two-tailed p from standard normal
    p = 2 * (1 - _standard_normal_cdf(abs(z)))
    return p


def _standard_normal_cdf(z: float) -> float:
    return (1 + math.erf(z / math.sqrt(2))) / 2


def wilcoxon_test(a: list[float], b: list[float]) -> float:
    """Two-tailed Wilcoxon signed-rank test for paired samples a and b."""
    if len(a) != len(b):
        raise ValueError("Paired samples must have equal length")
    diffs = [x - y for x, y in zip(a, b)]
    n = len([d for d in diffs if d != 0])
    if n <= 25:
        return _sign_rank_exact(diffs)
    return _wilcoxon_asymptotic(diffs)


# ---------------------------------------------------------------------------
# McNemar exact test
# ---------------------------------------------------------------------------

def mcnemar_exact(b: int, c: int) -> float:
    """Two-tailed exact McNemar p-value."""
    n = b + c
    if n == 0:
        return 1.0
    # Exact binomial test: H0: p=0.5
    obs = min(b, c)
    p = 0.0
    for k in range(obs + 1):
        p += _binom_pmf(n, k, 0.5)
    p *= 2  # two-tailed
    return min(p, 1.0)


def _binom_pmf(n: int, k: int, p: float) -> float:
    return _comb(n, k) * (p ** k) * ((1 - p) ** (n - k))


def _comb(n: int, k: int) -> float:
    if k < 0 or k > n:
        return 0.0
    result = 1.0
    for i in range(min(k, n - k)):
        result = result * (n - i) / (i + 1)
    return result


# ---------------------------------------------------------------------------
# Holm-Bonferroni correction
# ---------------------------------------------------------------------------

def holm_bonferroni(p_values: list[float], alpha: float = 0.05) -> list[bool]:
    """Return list of reject flags, one per p-value."""
    n = len(p_values)
    indexed = sorted(enumerate(p_values), key=lambda x: x[1])
    reject = [False] * n
    for rank, (i, p) in enumerate(indexed):
        threshold = alpha / (n - rank)
        if p <= threshold:
            reject[i] = True
        else:
            break
    return reject


# ---------------------------------------------------------------------------
# Clopper-Pearson confidence interval
# ---------------------------------------------------------------------------

def clopper_pearson(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    """Exact 1-alpha CI for a proportion."""
    if n == 0:
        return 0.0, 1.0
    lo = _beta_ppf(alpha / 2, k, n - k + 1) if k > 0 else 0.0
    hi = _beta_ppf(1 - alpha / 2, k + 1, n - k) if k < n else 1.0
    return lo, hi


def _beta_ppf(p: float, a: float, b: float) -> float:
    """Numerical approximation of Beta quantile (sufficient for n<=60)."""
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if _incomplete_beta(mid, a, b) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def _incomplete_beta(x: float, a: float, b: float) -> float:
    """Regularized incomplete beta function via continued fraction (Lentz)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbeta = math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
    front = math.exp(math.log(x) * a + math.log(1 - x) * b - lbeta) / a
    # Use symmetry for better convergence
    if x > (a + 1) / (a + b + 2):
        return 1 - _incomplete_beta(1 - x, b, a)
    # Lentz continued fraction
    cf = _lentz_cf(x, a, b)
    return front * cf


def _lentz_cf(x: float, a: float, b: float) -> float:
    TINY = 1e-30
    f = TINY
    C = f
    D = 0.0
    for m in range(200):
        for i in range(2):
            if i == 0:
                if m == 0:
                    num = 1.0
                else:
                    num = m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m))
            else:
                num = -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))
            D = 1 + num * D
            if abs(D) < TINY:
                D = TINY
            C = 1 + num / C
            if abs(C) < TINY:
                C = TINY
            D = 1 / D
            delta = C * D
            f *= delta
            if abs(delta - 1) < 1e-10:
                return f
    return f


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    p = argparse.ArgumentParser(description="Compute evaluation statistics")
    p.add_argument("--scores", nargs=2, required=True, metavar=("K3_CSV", "K5_CSV"))
    p.add_argument("--alpha", type=float, default=0.05)
    p.add_argument("--out", default="stats_report.json")
    args = p.parse_args()

    rows_a = load_scores(Path(args.scores[0]))
    rows_b = load_scores(Path(args.scores[1]))

    if len(rows_a) != len(rows_b):
        print(
            f"ERROR: score files have different row counts ({len(rows_a)} vs {len(rows_b)})",
            file=sys.stderr,
        )
        sys.exit(1)

    corr_a = [r.correctness for r in rows_a]
    corr_b = [r.correctness for r in rows_b]
    cite_a = [r.citation_ok for r in rows_a]
    cite_b = [r.citation_ok for r in rows_b]

    # H1: correctness
    p_h1 = wilcoxon_test(corr_a, corr_b)

    # H2: citation accuracy, McNemar 2x2 table
    n10 = sum(1 for a, b in zip(cite_a, cite_b) if a == 1 and b == 0)
    n01 = sum(1 for a, b in zip(cite_a, cite_b) if a == 0 and b == 1)
    p_h2 = mcnemar_exact(n10, n01)

    # Holm-Bonferroni
    rejections = holm_bonferroni([p_h1, p_h2], alpha=args.alpha)

    # Clopper-Pearson CIs for citation accuracy
    n = len(rows_a)
    k_a = sum(cite_a)
    k_b = sum(cite_b)
    ci_a = clopper_pearson(k_a, n, alpha=args.alpha)
    ci_b = clopper_pearson(k_b, n, alpha=args.alpha)

    # Descriptive stats
    mean_corr_a = sum(corr_a) / n if n else 0
    mean_corr_b = sum(corr_b) / n if n else 0
    prop_cite_a = k_a / n if n else 0
    prop_cite_b = k_b / n if n else 0

    report = {
        "n_pairs": n,
        "top_k_a": rows_a[0].top_k if rows_a else None,
        "top_k_b": rows_b[0].top_k if rows_b else None,
        "h1_correctness": {
            "mean_a": round(mean_corr_a, 4),
            "mean_b": round(mean_corr_b, 4),
            "wilcoxon_p": round(p_h1, 6),
            "rejected_at_alpha": rejections[0],
        },
        "h2_citation_accuracy": {
            "prop_a": round(prop_cite_a, 4),
            "prop_b": round(prop_cite_b, 4),
            "ci_a_95": [round(ci_a[0], 4), round(ci_a[1], 4)],
            "ci_b_95": [round(ci_b[0], 4), round(ci_b[1], 4)],
            "mcnemar_b": n10,
            "mcnemar_c": n01,
            "mcnemar_p": round(p_h2, 6),
            "rejected_at_alpha": rejections[1],
        },
        "holm_alpha": args.alpha,
    }

    out_path = Path(args.out)
    out_path.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    print(f"\nReport saved to: {out_path}")


if __name__ == "__main__":
    main()
