"""Tests for config.py."""

from __future__ import annotations

import os

import pytest

from fda_assistant.config import Config, _require


def test_require_set():
    os.environ["_TEST_VAR_KIRO"] = "hello"
    assert _require("_TEST_VAR_KIRO") == "hello"
    del os.environ["_TEST_VAR_KIRO"]


def test_require_unset_raises():
    os.environ.pop("_TEST_MISSING_KIRO", None)
    with pytest.raises(RuntimeError, match="_TEST_MISSING_KIRO"):
        _require("_TEST_MISSING_KIRO")


def test_config_defaults():
    cfg = Config()
    assert cfg.top_k >= 1
    assert cfg.score_threshold > 0.0
    assert cfg.max_question_chars > 0


def test_config_region_default():
    cfg = Config()
    # ap-south-1 is the default; env may override in CI so just check type
    assert isinstance(cfg.region, str)
    assert len(cfg.region) > 0
