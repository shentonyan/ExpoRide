# Privacy and governance contract

## Data minimization

- Public sensor summaries use 30-minute grid aggregates and suppress cells with fewer than three distinct riders.
- The dashboard publishes that suppressed grid summary plus a separate run-wide 30-minute exposure timeline.
- Public dashboard artifacts contain grid summaries, run-wide aggregate series, synthetic route geometry, and summary metrics.
- They do not contain rider IDs, raw GPS, raw sensor traces, or anomaly flags linked to individuals.
- The core pipeline accepts coarse grid IDs instead of latitude/longitude.
- Source datasets remain outside the repository.

## Credential disclosure

A verifier receives only:

- credential ID;
- units;
- issue and expiry time;
- scope;
- holder commitment;
- Ed25519 signature.

It does not receive a trajectory or exposure history.

## Threat model

| Threat | Control | Residual risk |
|---|---|---|
| Credential tampering | Ed25519 signature verification | Key compromise remains out of scope |
| Replay | Credential-ID replay cache | Cache must be shared and durable in production |
| Transfer | Frozen type, no transfer method, holder commitment | Credential lending / identity spoofing remains possible |
| Low-reading manipulation | Baseline shrinkage, neighbor consistency, coverage checks | Coordinated manipulation can evade detection |
| Punitive dispatch | Block-level governance interface | Platform code outside this repository can bypass the guard |
| Raw trajectory disclosure | Public artifact schema and aggregation tests | Upstream collectors require separate controls |

## Prohibited uses

ExpoRide must not be used for rider punishment, automated misconduct judgments, cross-platform employment credit, health diagnosis, or covert location tracking.

## Production requirements

A live pilot would require informed consent, data-protection review, retention limits, access logs, key rotation, incident response, accessibility testing, rider representation, and an independent ethics review.
