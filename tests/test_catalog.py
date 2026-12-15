import json
from pathlib import Path

import pytest

from devtools import catalog, scenarios
from devtools.pipeline import run_pipeline
from devtools.report import run_summary

ROWS = catalog.all_rows({name: scenarios.get_scenario(name) for name in catalog.ENTRIES})
SINGLE = [row for row in ROWS if row.kind == "single"]
TIMELINE = [row for row in ROWS if row.kind == "timeline"]


def test_every_scenario_has_a_catalog_entry() -> None:
    assert set(catalog.ENTRIES) == set(scenarios.SCENARIOS)


def test_entries_use_known_levels() -> None:
    for row in ROWS:
        assert set(row.behaviors) <= set(catalog.BEHAVIORS), row.name
        for axis, levels in row.tags.items():
            assert set(levels) <= set(catalog.AXES[axis][1]), (row.name, axis)


@pytest.mark.parametrize(
    "name",
    [
        pytest.param(
            name,
            marks=pytest.mark.xfail(strict=True, reason=entry.known_gap),
        )
        if entry.known_gap
        else name
        for name, entry in catalog.ENTRIES.items()
    ],
)
def test_scenario_meets_its_expectation(name: str) -> None:
    summary = run_summary(run_pipeline(scenarios.get_scenario(name)))
    assert catalog.failures(catalog.ENTRIES[name].expect, summary) == []


def test_every_level_is_checked_or_explained() -> None:
    reasons = {**catalog.UNCOVERED, **catalog.COVERED_ELSEWHERE}
    checked = catalog.coverage(SINGLE)
    measured = catalog.coverage(TIMELINE)
    unexplained = [
        key
        for key, names in checked.items()
        if not names and not measured[key] and key not in reasons
    ]
    assert unexplained == []
    assert [key for key in reasons if checked[key]] == []


def test_every_behavior_is_covered_or_explained() -> None:
    reasons = {**catalog.BEHAVIOR_GAPS, **catalog.BEHAVIOR_ELSEWHERE}
    cells = catalog.behavior_coverage(ROWS)
    assert [b for b, names in cells.items() if not names and b not in reasons] == []
    assert [b for b in catalog.BEHAVIOR_GAPS if cells[b]] == []


def test_every_output_value_is_checked_or_explained() -> None:
    cells = catalog.output_coverage()
    assert [
        key for key, names in cells.items() if not names and key not in catalog.OUTPUT_ELSEWHERE
    ] == []
    assert [key for key in catalog.OUTPUT_ELSEWHERE if cells[key]] == []


def test_catalog_document_is_up_to_date() -> None:
    path = Path(catalog.__file__).with_name("scenario_catalog.md")
    text = path.read_text(encoding="utf-8")
    assert catalog.replace_generated(text, catalog.render(ROWS)) == text


def test_recorded_timeline_meets_its_criteria() -> None:
    path = Path(__file__).parents[1] / "experiments/scenario_results/timeline/summary.json"
    summary = json.loads(path.read_text(encoding="utf-8"))["scenarios"]
    assert set(catalog.timeline_failures(summary)) == set(catalog.TIMELINE_KNOWN_FAILURES)
