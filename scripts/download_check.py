from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def digest(path: Path) -> tuple[str, int]:
    checksum = hashlib.sha256()
    size = 0
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            checksum.update(chunk)
            size += len(chunk)
    return checksum.hexdigest(), size


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Hash local datasets and optionally verify SHA-256."
    )
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--expect", action="append", default=[], metavar="PATH=SHA256")
    args = parser.parse_args()
    expected = dict(item.split("=", 1) for item in args.expect)
    report = []
    for path in args.paths:
        checksum, size = digest(path)
        matches = expected.get(str(path))
        report.append(
            {
                "path": str(path),
                "bytes": size,
                "sha256": checksum,
                "expected_sha256": matches,
                "matches": matches == checksum if matches else None,
            }
        )
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if all(item["matches"] is not False for item in report) else 1


if __name__ == "__main__":
    raise SystemExit(main())
