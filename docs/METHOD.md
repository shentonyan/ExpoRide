# Method

## 1. Relative inhaled-dose proxy

For rider `i` and time `t`:

```text
dose_i(t) = pm25_calibrated(t) × ventilation_rate(speed_i) × Δt
```

Ventilation is linearly approximated from 0.5 m³/h at rest to 3.0 m³/h at 25 km/h and multiplied by `metabolic_multiplier`. This is a **relative proxy**, not a measured lung dose or clinical outcome.

## 2. Baseline and empirical Bayes shrinkage

For each rider and hour-of-day bin, the first three simulated workdays provide a median and median absolute deviation (MAD). Population hour-bin statistics provide a prior.

```text
λ_i = n_i / (n_i + κ)
shrunk_median_i = λ_i × individual_median_i + (1 − λ_i) × population_median_i
shrunk_mad_i    = λ_i × individual_mad_i    + (1 − λ_i) × population_mad_i
z_i(t) = |dose_i(t) − shrunk_median_i| / (shrunk_mad_i + ε)
exposure_score_i(t) = 1 − exp(−z_i(t))
```

The default κ is 10; tests cover κ = 0. Shrinkage counts use reference-period observations only, so later days cannot change the fitted prior weight. The deviation score is bounded in `[0, 1]`.

A separate population-relative score prevents stable high exposure from being rewarded merely for matching a personal baseline:

```text
ratio_i(t) = dose_i(t) / (population_hour_median_i + ε)
population_exposure_score_i(t) = ratio_i(t) / (1 + ratio_i(t))
```

This score is also bounded in `[0, 1]`: 0.5 at the population hour median, 1/3 at half that median, and 2/3 at twice that median. It is a relative comparison, not a clinical threshold.

## 3. Trend

The last six 30-minute windows are fitted with a linear slope. A positive slope plus a current value above the reference-period 90th percentile marks `trend_increasing`.

## 4. Credentials

Daily qualification requires:

- daily median population-relative exposure score at or below the population 40th percentile;
- at least 12 covered hours;
- at least 360 observations.

One unit is issued per qualifying day. Three consecutive qualifying days add one bonus unit. Credentials are Ed25519 signed, expire after seven days, disclose minimal claims, and are checked for holder binding, tampering, expiry, and replay.

The holder commitment discourages transfer but does **not** prove a real-world identity or prevent credential lending.

## 5. Consistency and governance

Within each grid and 30-minute window, readings are reduced to one mean per rider. For each rider, the median and MAD are computed from the other distinct riders only; repeated readings and the subject rider cannot satisfy `min_neighbor_riders`. Readings beyond the configured robust threshold are flagged. Flags are audit signals only. The dispatch API accepts authorized block-level weight adjustments and rejects malformed identifiers, individual rider identifiers, anomaly counts, or blocks outside its allow-list.

## 6. Constrained route generation

Three weighted shortest paths are generated on a legal cycling graph:

- fastest: minimum travel time;
- lowest exposure: minimum dose proxy;
- balanced: travel minutes plus a dose penalty.

Routes are compared on travel time, dose proxy, and delay. A route passes the demo constraints when it uses cycling-legal edges and stays within the configured delay budget. The recommended route is the lowest-dose feasible non-fastest option, falling back to the fastest route when no alternative passes. The demo does not measure an on-time delivery rate.

## 7. Fake scenario

A seeded subset of riders receives `pm25_calibrated × 0.6`. The pipeline reports anomaly detection, qualification rates, and fake/honest credential-unit ratios. A ratio below 1 means the fake scenario did not inflate credential units in this synthetic run; a ratio above 1 exposes inflation risk. Ratios are reported as `null`/`n/a` when the comparator group has zero units, rather than as a misleading zero or infinity. These results are not proof of real-world resistance.
