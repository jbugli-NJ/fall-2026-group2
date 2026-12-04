"""
Script to merge different benchmark files together.
"""

# Imports

import argparse
import json
from pathlib import Path

from monty_tool.gap_analysis.label import (
    HumanJudgment, load_judgments, pairs_for_comparison, save_progress,
)
from monty_tool.gap_analysis.plotting import build_summary_plot
from monty_tool.gap_analysis.run import RUBRIC_VERSION, summarize_runs
from monty_tool.gap_analysis.schemas import SavedAnalysisRun


# Entrypoint

def main() -> None:
    parser = argparse.ArgumentParser(description='Merge gap analysis benchmark files together')
    parser.add_argument(
        'output', nargs='?', type=Path,
        default=Path('benchmarks/gap_analysis/results.json'),
        help='Destination JSON; defaults to benchmarks/gap_analysis/results.json.',
    )
    args = parser.parse_args()
    paths = sorted(Path('benchmarks/gap_analysis').rglob('results.json'))
    if not paths:
        parser.error('No results.json files found under benchmarks/gap_analysis.')

    runs = [
        SavedAnalysisRun.model_validate(record)
        for path in paths
        for record in json.loads(path.read_text(encoding='utf-8'))['runs']
    ]
    summary = summarize_runs(runs)
    label_paths = sorted(Path('benchmarks/gap_analysis').rglob('human_judgments.json'))
    judgments: dict[tuple[str, str], HumanJudgment] = {}
    for path in label_paths:
        for record in load_judgments(path):
            key = (record.pair_id, record.rater_id)
            if key in judgments and judgments[key] != record:
                raise ValueError(
                    f'Conflicting human judgments for pair {record.pair_id} '
                    f'and rater {record.rater_id!r} in {path}.'
                )
            judgments[key] = record
    payload = {
        'runs': [run.model_dump(mode='json') for run in runs],
        'summary': summary,
        'summary_rubric_version': RUBRIC_VERSION,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + '\n',
        encoding='utf-8',
    )
    svg_path = args.output.with_name('summary.svg')
    build_summary_plot(summary).savefig(svg_path)
    if label_paths:
        labels_path = args.output.with_name('human_judgments.json')
        save_progress(
            path=labels_path, judgments=list(judgments.values()),
            pairs=pairs_for_comparison(runs),
        )
        print(f'Merged {len(judgments)} human judgments into {labels_path}')
        print(f'Saved {labels_path.with_suffix(".svg")}')
    print(f'Merged {len(runs)} runs from {len(paths)} files into {args.output}')
    print(f'Saved {svg_path}')


if __name__ == '__main__':
    main()
