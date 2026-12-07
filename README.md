# Exploring Applications for the Montandon Global Crisis Data Bank

## Contributors

- Jeongmin An (zds6799@gmail.com)
- Jehan Bugli (jehan.bugli@gwmail.gwu.edu)
- Aidan Carlisle (aidan.carlisle@gwmail.gwu.edu)

## Overview

This repository explores applications for the International Federal of Red Cross (IFRC)
global crisis data bank, including information on global crisis, impacts, and operational responses.

This aims to create a proof-of-concept pipeline for understanding the available data more intuitively,
blending various approaches through a network science lens.

### Dataset

This project centers around the [Montandon Global Crisis Data Bank](https://montandondata.org/).
The data bank uses a modified version of the [SpatioTemporal Asset Catalogs (STAC) specification](https://stacspec.org/en),
including added custom fields and aggregating information from multiple sources.

Data bank access requires an IFRC GO account and authorization token for API access; contact IFRC for assistance.

## Development setup

### System dependencies

While standard Python/pip commands can be used, this project is built using [Astral's uv project/package manager](https://docs.astral.sh/uv/).
See linked documentation for installation and basic use.

Other tools include:

- [The AWS CLI](https://aws.amazon.com/cli/) to authenticate S3 bucket access
- `python3.14-dev` (may be required for Ubuntu as a PyTorch dependency)

### nbstripout

This project uses `nbstripout` in development dependencies, enforcing it in `.gitattributes` so that notebook outputs are not committed.
Set this up locally with `uv run nbstripout --install` to activate the output filter after syncing.

### AWS credentials

Install the [AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html).
The most convenient approach is to configure the default profile using information available in the console.
Review [SSO configuration documentation](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sso.html) for assistance.
```bash
aws configure sso --profile default
aws sso login
```

Run `aws sso login` again when the session expires.
On a headless machine, use device authorization and open the URL on a device with a browser;
these flags can also be used for initial configuration:

```bash
aws sso login --use-device-code --no-browser
```

### AWS and S3 settings

Data tools use a shared S3 bucket and prefix. The examples below use these defaults, which are also present in the code:

`AWS_BUCKET`: `dats-capstone`
`AWS_BUCKET_PREFIX`: `shared/group2/`


Set `AWS_BUCKET` and `AWS_BUCKET_PREFIX` in the environment to use a different location.

S3 folders are object key prefixes. Surrounding whitespace and slashes are trimmed,
and one trailing slash is added; nested paths are supported.

If `AWS_BUCKET_PREFIX` is unset, blank, or only slashes, the tools log a warning and fall back to `shared/group2/`.
`AWS_BUCKET` still defaults to `dats-capstone`.

### Bedrock authentication

AWS SSO credentials can be used to access Bedrock automatically.
Sonnet 4.5 (`us.anthropic.claude-sonnet-4-5-20250929-v1:0`) is the whitelisted model ID.

### Neo4j

This repository contains a [Docker compose](docker-compose.yml) file to set up a local Neo4j instance for testing.
To prep your instance, you can execute the following commands from the repository root (may require alterations based on OS/installation):

```bash
# Launch the Neo4j instance; -d runs it in the background
sudo docker compose up -d

# Set up the new instance with constraints/etc.
uv run -m monty_tool.network.initialize
```

Once running, this should be accessible via [Neo4j browser](http://localhost:7474/browser/).
The test instance is automatically set up with user `neo4j` and password `password`.
The browser UI can be used for exploration and basic queries.

## Data workflows

### Updating raw Montandon data

`update-raw-data` fetches complete collections into `data/raw/` and uploads them
to `<AWS_BUCKET_PREFIX>/raw/` in `AWS_BUCKET`. It uses `MONTANDON_API_TOKEN`.
Each run replaces the selected collection files with a fresh download.

```bash
uv run update-raw-data --collection emdat-events --no-geometry
```

Omitting `--collection` refreshes all Montandon collections. The flag accepts
multiple collection IDs. `--no-geometry` produces `.nogeom.jsonl.gz` files;
`--no-upload` keeps the downloaded files locally.

The graph and footprint workflows below use these collections:

- `emdat-events`
- `emdat-impacts`
- `gdacs-events`
- `ifrcevent-events`
- `ifrcevent-impacts`
- `cems-response`
- `gdacs-hazards`
- `usgs-events`

Saves with geometry are required for weather collection and footprints, especially `gdacs-hazards`.

### Footprint data

While optional for certain steps below, ShakeMap footprint data must be updated for gap analysis pipelines and more.

The following collections are included:
- CEMS (`cems-response`)
- GDACS (`gdacs-hazards`)
- USGS (`usgs-events`)

Provided that raw data has been updated for these collections (with geometry enabled), footprint data is retrieved via:
```bash
uv run update-footprint-data
```

Note that the USGS process links to an external data source, while CEMS and GDACS build footprint data with Montandon records.

ShakeMaps link to GDACS and EM-DAT quakes by time and distance (see
[quake_links.py](src/monty_tool/geo/quake_links.py)), since Montandon's USGS events rarely have usable country codes.

### Collecting Media Cloud news from S3 disaster records

The news collector reads `<AWS_BUCKET_PREFIX>/raw/<collection>.jsonl.gz` from
`AWS_BUCKET` (default: `dats-capstone`). Set AWS credentials as described above.
For execution, obtain a personal [Media Cloud API key](https://www.mediacloud.org/documentation/search-api-guide)
and set `MEDIACLOUD_API_KEY` locally.

Find source collection IDs in the [Media Cloud Directory](https://www.mediacloud.org/media-cloud-directory).
For example, `34412234` selects US National news sources. A collection selects publishers, not event locations.
The same selected collections are used for every event in a run; repeat `--media-collection-id` for broader coverage.

This example previews planned searches for GDACS events in the date range, using US National news sources:

```bash
uv run python -m monty_tool.news.cli --dry-run \
  --collection gdacs-events \
  --start-date 2025-01-01 --end-date 2025-06-01 \
  --media-collection-id 34412234
```

`--dry-run` reads the disaster data and shows planned searches without making Media Cloud requests or saving results.
To collect and classify, use `--execute` instead and supply a Qwen `--model` and a run-wide `--request-limit`.

Each disaster gets one search page of up to 100 candidates and up to three article-fetch attempts;
override the latter with `--max-body-attempts`. Empty searches count toward the request limit.
Use `--random` to search disasters in random order.
Add `--s3-upload` to reuse matching S3 snapshots and upload new results; otherwise, results are saved locally.
S3 uploads are required for network integration.
Use `--refresh` to recollect an event's snapshot.

Choose collection IDs that cover the events of interest: the US collection
alone does not provide global publisher coverage. If the raw input is a
`.nogeom.jsonl.gz` file, add `--no-geometry`. Publisher bodies may be
unavailable, leaving some candidates `uncertain`.

### Updating NASA POWER data in S3

The NASA POWER tool uses the same bucket and prefix settings. It reads Montandon
records from `<prefix>/raw/` and writes weather results to
`<prefix>/nasa_power/weather.jsonl.gz`.

```bash
export AWS_BUCKET="dats-capstone"
export AWS_BUCKET_PREFIX="shared/group2/"
uv run update-nasa-power-data
```

Use `--from-date YYYY-MM-DD --to-date YYYY-MM-DD` to filter selected records by start date.

### Updating IFRC GO data in S3

GO events and appeals are separate from the Montandon collections and required for building the network.
With the [AWS settings](#aws-and-s3-settings) configured, run:

```bash
uv run update-go-data
```

This downloads public GO records to `data/go/` and uploads them to `<prefix>/go/event.jsonl.gz` and `<prefix>/go/appeal.jsonl.gz` in `AWS_BUCKET`.
The endpoints are publicly accessible (no authentication required).

### Building a local network from S3 data

Tools are available to populate the local Neo4j instance with saved data in an S3 bucket.
Complete the [Neo4j setup](#neo4j) and use the [AWS and S3 settings](#aws-and-s3-settings).

`update_network_node_data` reads the source files under `<prefix>/raw/` and `<prefix>/go/`. It validates the records, generates Montandon embeddings, and writes the resulting node data under `<prefix>/node_data/`.

```bash
export AWS_BUCKET="dats-capstone"
export AWS_BUCKET_PREFIX="shared/group2/"
uv run update-network-node-data
```

`setup_network` downloads that node data and rebuilds the local Neo4j graph.
Use carefully because this clears the existing local graph before loading new data.
This must be run after the initial Docker compose step to set up the Neo4j instance.

When including footprint data, run that update process prior to network setup.

```bash
export AWS_BUCKET_PREFIX="shared/group2/"
uv run update-footprint-data # Optional by use case if not completed earlier
uv run setup-network
```

Use the same bucket and prefix when generating and loading node data. For example,
set `export AWS_BUCKET_PREFIX="shared/group2/"` before running both commands.

## Demo app

![Demo of the chatbot answering a question about floods in Nepal](demo/fig/chatbot_nepal_flood_example.webp)

The Streamlit demo in [`demo/`](demo/) answers questions with the assistant and shows
each graph query it ran, with its arguments and returned rows, and the record IDs
behind the answer. Run it from the repository root so it picks up
`.streamlit/config.toml`:

```bash
# Bedrock (Sonnet 4.5) against the local Neo4j graph
uv run streamlit run demo/app.py

# The local Qwen3.5-4B model instead of Bedrock
MONTY_UI_LOCAL=1 uv run streamlit run demo/app.py

# Replay the saved example in demo/fixtures.json; no graph or model needed
MONTY_UI_REPLAY=1 uv run streamlit run demo/app.py
```

When Neo4j is not reachable on `localhost:7687`, the app falls back to the replay.

## Benchmarking

```bash
uv run run-fact-benchmark --input-json 20261008_historical_weather.json
```

A benchmarking pipeline is available to test models against stored questions using network data.
By default, each benchmark invocation evaluates all stored benchmark seeds.
Each seed runs the selected questions twice, enabling and disabling query tools.
`--model` selects the model and `--limit` restricts both runs to the first N questions.
Use `--seed` to evaluate just one seed, for example:

```bash
uv run run-fact-benchmark --seed 2028 --input-json 20261008_news_synthesis.json
```

Use `--model bedrock` to evaluate the Bedrock assistant's default Sonnet 4.5 model with AWS credentials instead of a local model.
Reports and summaries record the Bedrock model ID; its revision is recorded as `not applicable`.

Results are saved under `benchmarks/<input name>/`.
Each seed run writes separate Markdown reports under `reports/`, named `<model>_<timestamp>.md`
and `<model>_no_tools_<timestamp>.md`.
CSV summaries and plots stay in the input's results directory as `summary.csv` and `summary.svg`.
The CSV records every seed run. The plot includes only completed runs matching the
current input hash, current model revisions, and full question count; runs restricted
with `--limit` are excluded unless they cover the full question set.
The baseline is labeled `(no tools)` in reports, summaries, and plots.

Markdown reports and CSV summaries store the full SHA-256 hash of the input file's
raw bytes, including whitespace. The hash covers the entire file even when runs are limited.

## Gap analysis

### Data requirements

Complete the [network setup](#building-a-local-network-from-s3-data) after preparing the sources below.

- **News (`news`):** Follow the [Media Cloud workflow](#collecting-media-cloud-news-from-s3-disaster-records).
- **Weather (`weather`):** Use existing S3 data or follow the [NASA POWER workflow](#updating-nasa-power-data-in-s3).
- **Footprints (`shakemap_footprints`):** Follow the [footprint workflow](#footprint-data).

### Running evaluations

A draft pipeline is available to compare answer coverage using Montandon alone vs. stored external data sources.

The following sample command runs evaluations using Sonnet 4.5 to answer and judge with news as the external source:

```bash
uv run run-gap-analysis \
  --answer-model bedrock \
  --judge-model bedrock \
  --external-sources "news" \
  --limit 20
```

To restrict the sample, append filters such as `--country-code JPN --hazard-name Earthquake`
and `--from-date 2000-01-01 --to-date 2025-12-31` to the command.

The accepted external sources are `news`, `weather`, and `shakemap_footprints`.
To reproduce the saved evaluations' configuration, run each source separately with
Sonnet 4.5 and a limit of 20 country and hazard pairs:

```bash
for source in news weather shakemap_footprints; do
  uv run run-gap-analysis \
    --answer-model bedrock \
    --judge-model bedrock \
    --external-sources "$source" \
    --limit 20
done
```

Separate invocations select eligible country and hazard pairs for each source.
Selecting all three sources together (also the default when `--external-sources` is omitted)
requires evidence for all three, restricting the eligible pairs.
Selected pairs depend on data currently loaded into the graph.

Choose local models or `bedrock` independently for answering and judging.
Edit questions in [templates.py](src/monty_tool/gap_analysis/templates.py).

Questions support EAP planning by country and hazard, using past disasters as evidence.
`--hazard-name` selects a name such as `Cyclone` or `Earthquake`; country and hazard filters are optional.
`--limit` defaults to 1. Use `--offset` (default: 0) to skip country and hazard pairs.

The evaluation pipeline retrieves up to 10 of the most recent disasters for each country and hazard combination.
Each question is answered using those core records, then again with the external evidence.

By default, each country and hazard must have stored data for every selected external source.
Different historical events can provide different sources.
Use `--no-require-external-data` to disable that filter.

IFRC GO responses and appeals are filtered by country, dates, and the hazard mapping in
[retrieval.py](src/monty_tool/gap_analysis/retrieval.py).
Hazards without a mapping produce a warning and no GO response records.

Outputs accumulate under `benchmarks/gap_analysis/`:

- `results.json`: each invocation's settings, answer and evidence S3 paths, token counts, errors,
  timings, and combined counts by external source.
- `summary.svg`: improvement rates by question type and external source, using separate model markers.

Summaries use the current rubric version and answering/judging model combinations.

### Cost estimation

To estimate the cost of the saved Sonnet 4.5 runs:

```bash
uv run -m monty_tool.gap_analysis.cost
```

This prints separate costs for core answers, external answers, and judging across all saved runs.
These are estimated based on token counts and existing Bedrock API documentation.

### Hand-labeling results

Hand-label judged pairs in the terminal using the following command (replacing with a custom ID):
```bash
uv run label-gap-analysis --rater-id jehan
```

Unlabeled pairs are shown in random order by default (`--random`).
Each new judgment records `--rater-id`; this flag is required.
Use `--no-random` to review them in results-file order.
Use `--review-labeled` to instead review existing labeled pairs that the given rater ID has not yet labeled.

Labels save to `human_judgments.json` beside the results, with one judgment per pair per rater.
On startup, labels for pairs no longer present in the results (or with a dated rubric) are deleted.
`human_judgments.svg` shows human vs. LLM judging comparison.

## Building the research paper

Building [the research paper](research_paper/Latex/Paper.tex) requires
`latexmk`, pdfLaTeX, BibTeX, and Inkscape. The paper uses the `IEEEtran`
document class, Times and Courier font metrics, and the `svg` package.

On Fedora:

```bash
sudo dnf install latexmk texlive-latex texlive-bibtex texlive-ieeetran \
  texlive-times texlive-courier texlive-svg inkscape
```

On macOS with [Homebrew](https://brew.sh/):

```bash
brew install --cask mactex-no-gui inkscape
```

From the repository root, build the PDF with:

```bash
cd research_paper/Latex
latexmk -pdf -shell-escape Paper.tex
```

The output is `research_paper/Latex/Paper.pdf`. The `svg` package uses
Inkscape to convert the figures during compilation, which requires
`-shell-escape`.
