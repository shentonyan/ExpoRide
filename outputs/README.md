# Generated outputs

These files are committed so the dashboard works without running the Python pipeline first.

- `metrics.csv`: long-form synthetic demonstration metrics.
- `run_metadata.json`: source type, seed, row count, configuration hash, and method identifiers.
- `figures/exposure_timeline.png`: synthetic PM2.5 timeline.
- `figures/route_tradeoff.png`: route time–dose comparison.
- `../dashboard/public/data/dashboard.json`: static frontend contract, including the k-suppressed sensor summary.

Regenerate from the repository root:

```bash
python scripts/run_all.py
```

The committed JSON, CSV, and metadata artifacts are deterministic for the pinned dependency versions. Figures are illustrative and may vary across operating systems or matplotlib versions.
