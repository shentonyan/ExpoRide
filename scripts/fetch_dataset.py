from __future__ import annotations

import argparse
import hashlib
import urllib.request
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Stream a user-provided dataset URL with SHA-256 verification."
    )
    parser.add_argument("url")
    parser.add_argument("output", type=Path)
    parser.add_argument("--sha256")
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    checksum = hashlib.sha256()
    request = urllib.request.Request(args.url, headers={"User-Agent": "ExpoRide/0.1"})
    with urllib.request.urlopen(request, timeout=60) as response, args.output.open("wb") as target:
        while chunk := response.read(1024 * 1024):
            checksum.update(chunk)
            target.write(chunk)
    actual = checksum.hexdigest()
    print(f"saved={args.output}\nsha256={actual}")
    return 0 if args.sha256 is None or args.sha256 == actual else 1


if __name__ == "__main__":
    raise SystemExit(main())
