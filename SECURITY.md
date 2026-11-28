# Security policy

## Supported version

ExpoRide `0.1.x` is the current prototype line.

## Reporting a vulnerability

Please open a private GitHub security advisory at:
`https://github.com/shentonyan/ExpoRide/security/advisories/new`

Do not include raw rider trajectories, credentials, private keys, or personal data in a public issue.

## Security scope

The prototype includes Ed25519-signed credentials, holder commitments, expiration checks, replay detection, input validation, and a block-level governance guard. It is **not** a production identity system and has not undergone an independent security audit.

Known limitations:

- A holder commitment does not prove a real-world identity or prevent credential lending.
- Consistency checks detect some anomalies but do not prevent all manipulation.
- The synthetic demo does not exercise live platform integrations.
- The demo issuer key is deterministically derived from the public configuration seed; it is suitable only for reproducible tests and must never be reused in production.
- Production deployment would require key management, rate limiting, consent workflows, retention controls, and a formal threat model.
