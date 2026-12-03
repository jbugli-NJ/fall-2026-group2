"""
Tests for the ad-hoc gap analysis benchmark result merge script.
"""

# Imports

import json
from pathlib import Path

import pytest

from monty_tool.gap_analysis import merge_results
from monty_tool.gap_analysis.schemas import SavedPairedResult


# Tests

def test_merge_results(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, saved_pair: SavedPairedResult,
) -> None:
    """
    Combine root and nested results and generate their summary plot.
    """
    root = tmp_path / 'benchmarks/gap_analysis'
    nested = root / 'shakemap'
    nested.mkdir(parents=True)
    batch = {
        'metadata': {'rubric_version': merge_results.RUBRIC_VERSION},
        'results': [saved_pair.model_dump(mode='json')],
    }
    for directory in (root, nested):
        (directory / 'results.json').write_text(json.dumps({'runs': [batch]}))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr('sys.argv', ['merge_results'])

    merge_results.main()

    merged = json.loads((root / 'results.json').read_text())
    assert len(merged['runs']) == 2
    assert merged['summary'][0]['results'][0]['improved'] == 2
    assert '<svg' in (root / 'summary.svg').read_text()
