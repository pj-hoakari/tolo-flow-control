from pathlib import Path

import pytest

from devtools import catalog, scenarios
from devtools.pipeline import run_pipeline
from devtools.report import run_summary

ROWS = catalog.all_rows({name: scenarios.get_scenario(name) for name in catalog.ENTRIES})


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


def test_every_level_is_covered_or_explained() -> None:
    reasons = {**catalog.UNCOVERED, **catalog.COVERED_ELSEWHERE}
    cells = catalog.coverage(ROWS)
    assert [key for key, names in cells.items() if not names and key not in reasons] == []
    assert [key for key in reasons if cells[key]] == []


def test_every_behavior_is_covered_or_explained() -> None:
    reasons = {**catalog.BEHAVIOR_GAPS, **catalog.BEHAVIOR_ELSEWHERE}
    cells = catalog.behavior_coverage(ROWS)
    assert [b for b, names in cells.items() if not names and b not in reasons] == []
    assert [b for b in reasons if cells[b]] == []


def test_catalog_document_is_up_to_date() -> None:
    path = Path(catalog.__file__).with_name("scenario_catalog.md")
    text = path.read_text(encoding="utf-8")
    assert catalog.replace_generated(text, catalog.render(ROWS)) == text
