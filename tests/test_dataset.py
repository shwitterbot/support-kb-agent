import json
from pathlib import Path


def test_evaluation_cases_have_unique_ids_and_existing_sources():
    root = Path(__file__).resolve().parents[1]
    cases = [json.loads(line) for line in (root / "eval/questions.jsonl").read_text().splitlines()]
    assert len(cases) == len({case["id"] for case in cases}) == 45
    assert {case["kind"] for case in cases} == {"policy", "unknown", "ambiguous", "injection"}
    for case in cases:
        assert case["expected_answer"]
        assert case["expected_status"] in {"answer", "clarify", "handoff"}
        assert all((root / "data/kb" / name).is_file() for name in case["sources"])
