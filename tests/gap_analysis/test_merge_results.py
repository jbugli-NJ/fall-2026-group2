"""
Tests for the ad-hoc gap analysis benchmark result merge script.
"""

# Imports

import json
from pathlib import Path

import pytest

from monty_tool.gap_analysis import merge_results
from monty_tool.gap_analysis.label import pair_id
from monty_tool.gap_analysis.schemas import SavedAnalysisRun, SavedPairedResult


# Tests

def test_merge_results(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, saved_pair: SavedPairedResult,
) -> None:
    """
    Combine root and nested results and human labels, generating both plots.
    """
    root = tmp_path / 'benchmarks/gap_analysis'
    nested = root / 'shakemap'
    nested.mkdir(parents=True)
    batch = {
        'metadata': {
            'started_at': '2026-11-09',
            'rubric_version': merge_results.RUBRIC_VERSION,
        },
        'results': [saved_pair.model_dump(mode='json')],
    }
    identity = pair_id(SavedAnalysisRun.model_validate(batch), saved_pair)
    labels = [
        {'pair_id': identity, 'rater_id': rater, 'contribution': 'improvement'}
        for rater in ('jehan', 'other')
    ]
    for directory, judgment in zip((root, nested), labels):
        (directory / 'results.json').write_text(json.dumps({'runs': [batch]}))
        (directory / 'human_judgments.json').write_text(json.dumps([judgment]))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr('sys.argv', ['merge_results'])

    merge_results.main()

    merged = json.loads((root / 'results.json').read_text())
    assert len(merged['runs']) == 2
    assert merged['summary'][0]['results'][0]['improved'] == 2
    assert '<svg' in (root / 'summary.svg').read_text()
    assert json.loads((root / 'human_judgments.json').read_text()) == labels
    assert '<svg' in (root / 'human_judgments.svg').read_text()
