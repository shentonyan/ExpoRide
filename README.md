# ExpoRide

**Privacy-preserving, exposure-aware routing and incentives for food-delivery cyclists in Hong Kong.**

[![CI](https://github.com/shentonyan/ExpoRide/actions/workflows/ci.yml/badge.svg)](https://github.com/shentonyan/ExpoRide/actions/workflows/ci.yml)
[![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![React](https://img.shields.io/badge/react-TypeScript-147D73?logo=react&logoColor=white)](dashboard/)
[![License: MIT](https://img.shields.io/badge/license-MIT-D49A3A)](LICENSE)

ExpoRide connects urban sensing to a constrained delivery decision:

```text
PM2.5 + weather + legal road network
        ↓
road-segment / time-window exposure estimate
        ↓
relative inhaled-dose proxy + uncertainty-aware baseline
        ↓
fastest / lowest-exposure / balanced route options
        ↓
ETA and road-legality constraints
        ↓
platform block-level incentive + signed rider-held daily credential
        ↓
privacy-safe evaluation and feedback
```

> **Evidence boundary:** The main dashboard uses synthetic data. The Hong Kong replay combines archived monitoring data with modeled routes and offers. Neither establishes street-level exposure, health effects, income effects, or rider behavior.

![Route trade-off](outputs/figures/route_tradeoff.png)

![Interactive dashboard overview](docs/assets/dashboard-overview.png)

## Hong Kong route replay

Open **Hong Kong replay** in the dashboard to compare all four modeled payment policies by pickup district and hour (HKT). Each direction counts once across the selected hours, even if multiple offers qualify. A route-hour counts a direction in one hour, regardless of order volume. The table reports promised Hong Kong dollars, with no observed payments or rider decisions.

Vite reads the supplement’s compressed direction table and eligible offers at startup. Restart the dev server after changing these inputs. Run `python docs/supplement/hong-kong-replay/verify.py` to reconcile the source tables and `npm test` in `dashboard/` to check the dashboard against the published totals. The other four tabs continue to use the synthetic demo.

The [research supplement](docs/supplement/hong-kong-replay/) follows 33,931 directed pickup–delivery pairs across 18 districts. It uses archived hourly air-quality observations and a dated road network. The supplement includes the [51-direction route atlas](docs/supplement/hong-kong-replay/route-atlas.pdf), derived offer records, and a check of the four payment policies.

## What is implemented

- **Sensing contracts** — validated privacy-safe CSV ingestion, an ICARUS adapter, deterministic synthetic data, provenance hashes, and a public aggregation boundary.
- **Exposure computing** — ventilation-adjusted dose proxy, rider baselines, population priors, empirical Bayes shrinkage, continuous scores, and trend detection.
- **Integrity controls** — Ed25519-signed credentials, expiry, holder commitments, replay detection, tamper rejection, neighbor consistency flags, and a block-level governance guard.
- **Constrained routing** — fastest, lowest-exposure, and balanced route generation with cycling legality and an explicit delay budget.
- **Interactive dashboard** — route map, decision-change comparison, exposure timeline, integrity diagnostics, and data/privacy contracts.
- **Reproducibility** — pinned dependencies, seeded generation, tests, linting, strict type checks, CI, and committed demo artifacts.

## Quick start

### Backend and artifacts

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pip install -e .

python scripts/run_all.py
python scripts/check_public_artifact.py
python -m pytest tests -q
```

Outputs:

- `outputs/metrics.csv`
- `outputs/run_metadata.json`
- `outputs/figures/`
- `dashboard/public/data/dashboard.json`

### Dashboard

```bash
cd dashboard
npm ci
npm run dev
```

Open the local URL printed by Vite. Production build:

```bash
npm run build
```

## Repository layout

```text
src/exporide/          Python package and CLI
configs/               Reproducible experiment parameters
schemas/               Privacy-safe sensor JSON schema
scripts/               Pipeline, download, and checksum tools
tests/                 Backend unit and integration tests
dashboard/             React + TypeScript dashboard
outputs/               Committed metrics, metadata, and figures
docs/                  Data, method, privacy, evaluation, references
.github/               CI, issue templates, and PR template
```

## Core method

The relative dose proxy is:

```text
dose = calibrated PM2.5 × ventilation_rate(speed) × Δt
```

Individual hour-of-day baselines are shrunk toward population priors with `κ = 10`, using reference-period counts only. Deviation and population-relative exposure scores are bounded in `[0, 1]`; incentives use the latter so stable high exposure is not rewarded merely for matching a personal baseline. Routes are compared on travel time and dose, then filtered by legal cycling edges and a deterministic delay budget. The demo does not estimate an on-time delivery rate.

Credentials disclose units, scope, validity, a holder commitment, and an Ed25519 signature—not trajectories. The current holder binding discourages transfer but does not prove real-world identity. The reproducible demo derives its issuer key from the public configuration seed, so it is not a production key. See [docs/METHOD.md](docs/METHOD.md) and [docs/PRIVACY.md](docs/PRIVACY.md).

## Data and policy alignment

The implementation is designed around:

- Hong Kong EPD fixed monitoring stations;
- Hong Kong Observatory weather;
- legal cycling road networks and platform ETA constraints;
- optional ICARUS personal-exposure data for adapter development;
- Hong Kong Smart City Blueprint 2.0 priorities in mobility, environmental sensing, open data, IoT, and cybersecurity.

See [docs/DATA.md](docs/DATA.md) and [docs/REFERENCES.md](docs/REFERENCES.md).

## Novelty boundary

Pollution-aware routing already exists. ExpoRide does **not** claim to be the first pollution-aware router. The proposed contribution is the integrated combination of:

1. uncertainty-aware exposure–delay optimization;
2. platform-side incentives that do not use individual anomaly flags for punishment;
3. worker-held, signed, minimally disclosing daily shift credentials.

## Evaluation status

The demo pipeline produces synthetic outputs. The seeded low-reading scenario is also a negative test: it can inflate credential issuance, and the dashboard reports that risk rather than claiming manipulation resistance. A field evaluation would use fastest-route, shortest-distance, low-exposure-only, and full ExpoRide baselines; measure dose, delay, on-time rate, income, overrides, model error, and integrity failures; and run a bounded pilot of roughly 40 cyclists with 12 sensor kits.

See [docs/EVALUATION.md](docs/EVALUATION.md) for the pilot design and proposed targets.

The [mathematical supplement](docs/supplement/README.md) gives the participation threshold, the supervisor's review decision and the road-contrast sensitivity proof for the Hong Kong delivery-order replay, with Lean 4 sources.

## Quality checks

```bash
python -m ruff check src tests scripts
python -m ruff format --check src tests scripts
python -m mypy src
python -m pytest tests -q

cd dashboard
npm run lint
npm test
npm run build
```

## Responsible use

Do not use ExpoRide for rider punishment, misconduct judgments, health diagnosis, covert tracking, or cross-platform employment credit. A production pilot requires consent, data-protection review, retention controls, secure key management, accessibility testing, rider representation, and independent ethics review.

## AI collaboration disclosure

This repository was initiated by **shentonyan** with implementation and documentation assistance from the **Qoder Desktop coding assistant (HungerG)** on 2026-11-28. The AI contribution is recorded in [docs/AI_COLLABORATION.md](docs/AI_COLLABORATION.md). The repository owner is responsible for review, scientific claims, and release.

## License and citation

MIT licensed. See [LICENSE](LICENSE) and [CITATION.cff](CITATION.cff).
