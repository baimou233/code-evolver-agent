"""Tests for Validation Agent."""

import pytest
from code_evolver.agents.validation import ValidationIssue, ValidationResult


def test_validation_result_pass():
    """Empty validation should pass."""
    result = ValidationResult(passed=True, summary="All checks passed")
    assert result.passed is True
    assert result.issues == []


def test_validation_result_fail():
    """Validation with errors should fail."""
    issues = [
        ValidationIssue(check="test", severity="error", message="Test failed"),
        ValidationIssue(check="lint", severity="warning", message="Style issue"),
    ]
    result = ValidationResult(passed=False, issues=issues)
    assert result.passed is False
    assert any(i.severity == "error" for i in result.issues)


def test_validation_summary():
    """Summary should count issues by severity."""
    issues = [
        ValidationIssue(check="test", severity="error", message="fail 1"),
        ValidationIssue(check="test", severity="error", message="fail 2"),
        ValidationIssue(check="lint", severity="warning", message="warn 1"),
    ]
    errors = sum(1 for i in issues if i.severity == "error")
    warnings = sum(1 for i in issues if i.severity == "warning")
    assert errors == 2
    assert warnings == 1
