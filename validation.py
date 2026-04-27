from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Protocol


@dataclass(frozen=True)
class ValidationIssue:
    code: str
    field: str
    message: str
    severity: str = "error"

    def to_dict(self) -> Dict[str, str]:
        return {
            "code": self.code,
            "field": self.field,
            "message": self.message,
            "severity": self.severity,
        }


class ValidationRule(Protocol):
    code: str

    def validate(self, submission: Dict[str, Any]) -> List[ValidationIssue]:
        ...


class CandidateIdRequiredRule:
    code = "required_candidate_id"

    def validate(self, submission: Dict[str, Any]) -> List[ValidationIssue]:
        if (
            "candidate_id" not in submission
            or not isinstance(submission["candidate_id"], str)
            or not submission["candidate_id"].strip()
        ):
            return [
                ValidationIssue(
                    code=self.code,
                    field="candidate_id",
                    message="candidate_id is required and must be a non-empty string",
                )
            ]
        return []


class ScoreRequiredRule:
    code = "score_required"

    def validate(self, submission: Dict[str, Any]) -> List[ValidationIssue]:
        if "score" not in submission:
            return [
                ValidationIssue(
                    code=self.code,
                    field="score",
                    message="score is required",
                )
            ]
        return []


class ScoreRangeRule:
    code = "score_range"

    def validate(self, submission: Dict[str, Any]) -> List[ValidationIssue]:
        if "score" not in submission:
            return []

        score = submission["score"]
        if not isinstance(score, int) or not (0 <= score <= 100):
            return [
                ValidationIssue(
                    code=self.code,
                    field="score",
                    message="score must be an integer between 0 and 100",
                )
            ]
        return []


class CompletedTypeRule:
    code = "completed_type"

    def validate(self, submission: Dict[str, Any]) -> List[ValidationIssue]:
        if "completed" in submission and not isinstance(submission["completed"], bool):
            return [
                ValidationIssue(
                    code=self.code,
                    field="completed",
                    message="completed must be a boolean if provided",
                )
            ]
        return []


class TagsTypeRule:
    code = "tags_type"

    def validate(self, submission: Dict[str, Any]) -> List[ValidationIssue]:
        if "tags" not in submission:
            return []

        tags = submission["tags"]
        if not isinstance(tags, list) or any(not isinstance(tag, str) for tag in tags):
            return [
                ValidationIssue(
                    code=self.code,
                    field="tags",
                    message="tags must be a list of strings",
                )
            ]
        return []


class TagsLimitRule:
    code = "tags_limit"

    def validate(self, submission: Dict[str, Any]) -> List[ValidationIssue]:
        tags = submission.get("tags")
        if isinstance(tags, list) and len(tags) > 5:
            return [
                ValidationIssue(
                    code=self.code,
                    field="tags",
                    message="no more than 5 tags are allowed",
                )
            ]
        return []


class RuleRegistry:
    def __init__(self, rules: Iterable[ValidationRule]) -> None:
        self._rules: Dict[str, ValidationRule] = {}
        for rule in rules:
            if rule.code in self._rules:
                raise ValueError(f"duplicate validation rule code: {rule.code}")
            self._rules[rule.code] = rule

    def get_enabled_rules(
        self,
        enabled_rules: Optional[Iterable[str]] = None,
        disabled_rules: Optional[Iterable[str]] = None,
    ) -> List[ValidationRule]:
        enabled = set(enabled_rules) if enabled_rules is not None else set(self._rules)
        disabled = set(disabled_rules or [])
        unknown = (enabled | disabled) - set(self._rules)
        if unknown:
            codes = ", ".join(sorted(unknown))
            raise ValueError(f"unknown validation rule code(s): {codes}")

        return [
            rule
            for code, rule in self._rules.items()
            if code in enabled and code not in disabled
        ]


DEFAULT_RULES: List[ValidationRule] = [
    CandidateIdRequiredRule(),
    ScoreRequiredRule(),
    ScoreRangeRule(),
    CompletedTypeRule(),
    TagsTypeRule(),
    TagsLimitRule(),
]

DEFAULT_REGISTRY = RuleRegistry(DEFAULT_RULES)


def validate_submission(
    submission: Dict[str, Any],
    enabled_rules: Optional[Iterable[str]] = None,
    disabled_rules: Optional[Iterable[str]] = None,
) -> Dict[str, Any]:
    """Validate a single assessment submission and return a JSON-safe report."""
    issues: List[ValidationIssue] = []
    for rule in DEFAULT_REGISTRY.get_enabled_rules(enabled_rules, disabled_rules):
        issues.extend(rule.validate(submission))

    issue_dicts = [issue.to_dict() for issue in issues]
    return {
        "valid": not issue_dicts,
        "issues": issue_dicts,
    }
