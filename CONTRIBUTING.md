# Contributing to ExpoRide

Thanks for improving ExpoRide. Contributions should preserve the project's core boundary: **software-logic evidence is not field evidence**.

## Development setup

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -r requirements-dev.txt
python -m pip install -e .
cd dashboard && npm ci && cd ..
```

## Required checks

```bash
python -m ruff check src tests scripts
python -m ruff format --check src tests scripts
python -m mypy src
python -m pytest tests -q
cd dashboard && npm run lint && npm test && npm run build
```

## Contribution rules

- Keep raw GPS and direct identifiers out of public artifacts.
- Do not add rider-level anomaly flags to dispatch or penalty logic.
- Label every synthetic, modeled, or illustrative result explicitly.
- Add tests for new invariants, especially credential verification and governance constraints.
- Update `docs/METHOD.md` when formulas or thresholds change.
- Never commit `.env` files, private keys, raw datasets, or tokens.

## Pull requests

Use the provided PR template. Describe the scientific or engineering claim, the evidence supporting it, and the remaining limitations.
