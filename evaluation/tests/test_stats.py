"""Tests for stats.py."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from stats import (
    _binom_pmf,
    _comb,
    _sign_rank_exact,
    _wilcoxon_asymptotic,
    clopper_pearson,
    holm_bonferroni,
    mcnemar_exact,
    wilcoxon_test,
)


# --- _comb ---

def test_comb_basic():
    assert _comb(5, 2) == pytest.approx(10.0)


def test_comb_zero_k():
    assert _comb(5, 0) == pytest.approx(1.0)


def test_comb_k_equals_n():
    assert _comb(4, 4) == pytest.approx(1.0)


def test_comb_k_gt_n():
    assert _comb(3, 5) == 0.0


# --- _binom_pmf ---

def test_binom_pmf_fair_coin():
    # P(X=1 | n=2, p=0.5) = 0.5
    assert _binom_pmf(2, 1, 0.5) == pytest.approx(0.5)


def test_binom_pmf_certainty():
    assert _binom_pmf(3, 3, 1.0) == pytest.approx(1.0)


# --- mcnemar_exact ---

def test_mcnemar_equal_discordant_pairs():
    # b=c means no difference → p should be 1.0
    p = mcnemar_exact(5, 5)
    assert p == pytest.approx(1.0, abs=0.01)


def test_mcnemar_all_one_direction():
    # Extreme: all discordant in one direction
    p = mcnemar_exact(10, 0)
    assert p < 0.05


def test_mcnemar_zero_discordant():
    p = mcnemar_exact(0, 0)
    assert p == 1.0


def test_mcnemar_small():
    # McNemar with b=0, c=1 → p=1.0 (insufficient evidence)
    p = mcnemar_exact(0, 1)
    assert p == pytest.approx(1.0, abs=0.01)


# --- wilcoxon_test ---

def test_wilcoxon_all_zero_diffs():
    a = [1.0, 1.0, 1.0]
    p = wilcoxon_test(a, a)
    assert p == 1.0


def test_wilcoxon_large_difference():
    a = [2.0] * 10
    b = [0.0] * 10
    p = wilcoxon_test(a, b)
    assert p < 0.05


def test_wilcoxon_paired_mismatch_raises():
    with pytest.raises(ValueError, match="equal length"):
        wilcoxon_test([1, 2], [1])


def test_wilcoxon_exact_path():
    # n <= 25 → exact path
    a = [2.0, 1.5, 2.0, 1.0, 2.0]
    b = [1.0, 1.0, 1.5, 0.5, 1.0]
    p = _sign_rank_exact([x - y for x, y in zip(a, b)])
    assert 0 < p <= 1.0


def test_wilcoxon_exact_one_sided_differences_regression():
    # 4 non-zero pairs, all favouring b, plus 26 ties: exact two-sided p = 2/16.
    # Previously returned 1.0 because W+ of (a - b) was 0.
    a = [1.0] * 4 + [2.0] * 26
    b = [2.0] * 4 + [2.0] * 26
    assert wilcoxon_test(a, b) == pytest.approx(0.125)
    assert wilcoxon_test(b, a) == pytest.approx(0.125)


def test_wilcoxon_asymptotic_path():
    # n > 25 → asymptotic
    n = 26
    a = [2.0] * n
    b = [0.0] * n
    p = _wilcoxon_asymptotic([x - y for x, y in zip(a, b)])
    assert p < 0.05


def test_wilcoxon_asymptotic_zero_diffs():
    a = [1.0] * 30
    p = _wilcoxon_asymptotic([0.0] * 30)
    assert p == 1.0


# --- holm_bonferroni ---

def test_holm_all_significant():
    p_values = [0.001, 0.002]
    rejections = holm_bonferroni(p_values, alpha=0.05)
    assert all(rejections)


def test_holm_none_significant():
    p_values = [0.9, 0.8]
    rejections = holm_bonferroni(p_values, alpha=0.05)
    assert not any(rejections)


def test_holm_one_significant():
    p_values = [0.001, 0.9]
    rejections = holm_bonferroni(p_values, alpha=0.05)
    assert rejections[0] is True
    assert rejections[1] is False


def test_holm_single_value():
    assert holm_bonferroni([0.03], alpha=0.05) == [True]


# --- clopper_pearson ---

def test_cp_all_success():
    lo, hi = clopper_pearson(10, 10)
    assert lo > 0.6
    assert hi == pytest.approx(1.0, abs=0.01)


def test_cp_no_success():
    lo, hi = clopper_pearson(0, 10)
    assert lo == pytest.approx(0.0, abs=0.01)
    assert hi < 0.4


def test_cp_half():
    lo, hi = clopper_pearson(5, 10)
    assert lo < 0.5 < hi


def test_cp_zero_n():
    lo, hi = clopper_pearson(0, 0)
    assert lo == 0.0
    assert hi == 1.0


def test_cp_contains_true_proportion():
    # 20 successes out of 25 → true p = 0.8 should be in CI
    lo, hi = clopper_pearson(20, 25)
    assert lo < 0.8 < hi


def test_mcnemar_symmetric():
    """b and c can be swapped without changing the p-value."""
    assert mcnemar_exact(3, 7) == pytest.approx(mcnemar_exact(7, 3), abs=1e-9)
