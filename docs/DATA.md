# Data sources and ingestion

## Evidence classes

| Source | Role | Status in this repository |
|---|---|---|
| Hong Kong EPD air-quality monitoring network | Fixed-station PM2.5 context | Documented target source; not bundled |
| Hong Kong Observatory | Weather and temperature context | Documented target source; not bundled |
| OpenStreetMap / legal cycling network | Road graph and routing constraints | Documented target source; demo uses a small synthetic graph |
| Platform order and ETA data | Delivery windows and service constraints | Documented target source; demo uses configured windows |
| ICARUS WP4 personal-exposure dataset | Adapter validation and method development | Optional external download; DOI below |
| Deterministic synthetic sensor stream | End-to-end software validation | Generated locally; shipped dashboard artifact |

## ICARUS

- DOI: `10.5281/zenodo.4601542`
- The dataset contains personal-exposure time series and fixed-station context.
- It is **not** a Hong Kong cycling trajectory dataset.
- The repository does not redistribute the dataset. Download it from the DOI page and follow the dataset license.
- Record the archive and per-file SHA-256 values before ingestion:

```bash
python scripts/download_check.py data/raw/icarus/*.xlsx
```

- `normalize_icarus()` maps source columns to the ExpoRide privacy-safe schema. Participant IDs are pseudonymized from the complete source identifier with SHA-256 and deterministic collision checks; this is pseudonymization, not anonymization. A grid assignment or a separate spatial join is required because personal-exposure time alone does not identify a road segment.

## Privacy-safe sensor schema

See `schemas/sensor.schema.json`.

Required fields:

- `timestamp`: timezone-aware observation time
- `rider_id`: pseudonymous `rider_NNN`
- `grid_id`: coarse `gXX_YY` block identifier
- `pm25_calibrated`: non-negative calibrated PM2.5
- `temperature`: degrees Celsius
- `humidity`: percent relative humidity

Optional:

- `speed_kmh`: cycling speed used by the ventilation proxy

Raw latitude/longitude is not required by the pipeline and must not be written to public outputs. The validator projects only the allowed columns above, so extra source fields are not propagated into the processed frame.

## Deterministic synthetic generator

The default demo generates 56 pseudonymous riders over seven days at one-minute resolution. PM2.5 combines commute peaks, spatial corridor effects, rider bias, and seeded noise. A seeded subset receives a 0.6 multiplier to test low-reading manipulation.

This stream can validate parsing, scoring, credential logic, consistency flags, and route constraints. It cannot validate Hong Kong exposure, route effects, health outcomes, income effects, or rider behavior.

## External download helper

`fetch_dataset.py` accepts a URL explicitly supplied by the user. It streams to disk, prints SHA-256, and optionally fails if the checksum does not match. The repository intentionally does not hard-code a large download URL.
