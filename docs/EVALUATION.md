# Evaluation plan

## Current evidence

The shipped demo is a deterministic synthetic run. It establishes that the software pipeline executes, produces privacy-safe artifacts, enforces route constraints, and detects the tested credential failures. It does not establish field effectiveness. The seeded low-reading scenario is a negative test: reported credential inflation above 1 indicates vulnerability, and a ratio is undefined when its comparator group has zero units.

## Baselines

1. Fastest legal route.
2. Shortest-distance legal route.
3. Lowest-exposure route without incentives.
4. Full ExpoRide route plus incentive logic.

## Primary outcomes

- per-trip relative inhaled-dose proxy;
- shift-level cumulative dose proxy;
- P90 trip exposure.

## Service outcomes

- on-time delivery rate;
- mean and P95 added delay;
- detour distance;
- route override rate.

## Labor outcomes

- net hourly income;
- acceptance rate;
- perceived fairness and fatigue;
- access to rest or lower-exposure assignments.

## Model and integrity outcomes

- PM2.5 MAE and RMSE;
- uncertainty coverage;
- map-matching failure rate;
- credential tamper/replay rejection;
- fake-reading detection and credential inflation;
- anomaly review rate and false positives.

## Proposed pilot

- one platform;
- two Hong Kong districts;
- approximately 40 cyclists;
- 12 mobile sensor kits;
- eight weeks;
- PM2.5 first; NO2 only after validation.

## Design targets

Targets are hypotheses for a pilot, not results:

- approximately 10% reduction in per-trip dose proxy;
- no more than 2 minutes median added time;
- no more than a 2 percentage-point decline in on-time rate;
- no material loss in net hourly income;
- no raw trajectory access by the platform analytics endpoint.

## Exclusions

Citywide deployment, cross-platform employment credit, misconduct flagging, token issuance, clinical claims, and long-term health outcomes are outside the current scope.
