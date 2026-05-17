"""Tests for Context Agent."""

import pytest
from code_evolver.agents.context import ContextResult


def test_context_result_defaults():
    """ContextResult should have sensible defaults."""
    result = ContextResult()
    assert result.related_code == []
    assert result.historical_prs == []
    assert result.conventions == []
    assert result.similar_modules == []
    assert result.summary == ""
    assert result.token_usage == 0


def test_context_result_with_data():
    """ContextResult should hold provided data."""
    result = ContextResult(
        related_code=["def foo(): pass"],
        summary="Found 1 related function",
        token_usage=500,
    )
    assert len(result.related_code) == 1
    assert result.token_usage == 500
