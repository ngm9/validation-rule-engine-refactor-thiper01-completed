import json
from typing import Any, Dict

from validation import validate_submission


def main() -> None:
    sample_submission: Dict[str, Any] = {
        "candidate_id": "Thiago",
        "score": 95.5,
        "completed": True,
        "tags": ["python", "backend", "3", "4", 5],
    }

    report = validate_submission(sample_submission, disabled_rules=["tags_type"])
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
