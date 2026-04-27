import json
from typing import Any, Dict, List

import pytest

from validation import validate_submission


def _make_valid_submission() -> Dict[str, Any]:
    return {
        "candidate_id": "cand_123",
        "score": 90,
        "completed": True,
        "tags": ["python", "backend"],
    }


def _issue_codes(result: Dict[str, Any]) -> List[str]:
    return [issue["code"] for issue in result["issues"]]


def _issue_messages(result: Dict[str, Any]) -> Dict[str, str]:
    return {issue["code"]: issue["message"] for issue in result["issues"]}


def test_valid_submission_has_no_issues() -> None:
    submission = _make_valid_submission()
    result = validate_submission(submission)

    assert isinstance(result, dict)
    assert result["valid"] is True
    assert result["issues"] == []
    json.dumps(result)


def test_invalid_submission_collects_structured_issues() -> None:
    submission = _make_valid_submission()
    submission["candidate_id"] = ""
    submission["score"] = -5

    result = validate_submission(submission)

    assert result["valid"] is False
    assert all(
        set(issue) == {"code", "field", "message", "severity"}
        for issue in result["issues"]
    )
    assert {
        ("required_candidate_id", "candidate_id"),
        ("score_range", "score"),
    }.issubset({(issue["code"], issue["field"]) for issue in result["issues"]})
    messages = _issue_messages(result)
    assert (
        messages["required_candidate_id"]
        == "candidate_id is required and must be a non-empty string"
    )
    assert messages["score_range"] == "score must be an integer between 0 and 100"
    assert all(issue["severity"] == "error" for issue in result["issues"])


def test_missing_score_reports_required_issue_only() -> None:
    submission = _make_valid_submission()
    del submission["score"]

    result = validate_submission(submission)

    assert _issue_codes(result) == ["score_required"]
    assert _issue_messages(result)["score_required"] == "score is required"


def test_rule_registry_can_disable_rules_and_preserves_order() -> None:
    submission = _make_valid_submission()
    submission["candidate_id"] = ""
    submission["score"] = -5
    submission["completed"] = "yes"

    result = validate_submission(
        submission,
        disabled_rules=["score_range"],
    )

    assert _issue_codes(result) == ["required_candidate_id", "completed_type"]


def test_rule_registry_can_enable_subset() -> None:
    submission = _make_valid_submission()
    submission["candidate_id"] = ""
    submission["score"] = -5

    result = validate_submission(
        submission,
        enabled_rules=["score_range"],
    )

    assert _issue_codes(result) == ["score_range"]


def test_unknown_rule_code_raises_error() -> None:
    with pytest.raises(ValueError, match="unknown validation rule code"):
        validate_submission(_make_valid_submission(), enabled_rules=["missing_rule"])


@pytest.mark.parametrize(
    ("field", "value", "expected_code"),
    [
        ("completed", "yes", "completed_type"),
        ("tags", "python", "tags_type"),
        ("tags", ["python", 3], "tags_type"),
        ("tags", ["a", "b", "c", "d", "e", "f"], "tags_limit"),
    ],
)
def test_optional_field_rules(field: str, value: Any, expected_code: str) -> None:
    submission = _make_valid_submission()
    submission[field] = value

    result = validate_submission(submission)

    assert expected_code in _issue_codes(result)
