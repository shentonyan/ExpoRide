"""Check the replay supplement using Python's standard library."""

import csv
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def rows(filename):
    path = DATA / filename
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def key(row):
    return row["start"], row["end"]


def main():
    summary = json.loads((DATA / "summary.json").read_text(encoding="utf-8"))
    directions = {}
    districts = defaultdict(Counter)
    for row in rows("directions.csv.gz"):
        pair = key(row)
        require(pair not in directions, f"Duplicate direction {pair}")
        directions[pair] = row
        counts = districts[row["district"]]
        counts["sampled_od"] += 1
        for hours, pairs in (
            ("eligible_hours", "eligible_od"),
            ("fixed_hours", "fixed_od"),
            ("top_hours", "topup_od"),
        ):
            value = int(row[hours])
            counts["topup_hours" if hours == "top_hours" else hours] += value
            counts[pairs] += int(value > 0)
        counts["valid_hours"] += int(row["valid_hours"])

    district_rows = list(rows("districts.csv"))
    require(len(district_rows) == len(districts) == 18, "District count mismatch")
    require({r["district"] for r in district_rows} == set(districts), "District labels differ")
    for row in district_rows:
        calculated = districts[row["district"]]
        require(all(int(row[k]) == v for k, v in calculated.items()), row["district"])

    seen = set()
    by_pair = defaultdict(Counter)
    totals = []
    accepted = []
    for _ in range(4):
        totals.append(Counter(hours=0, reviews=0, promised=0))
        accepted.append(set())
    for row in rows("eligible-offers.csv"):
        pair = key(row)
        event = (*pair, row["hour_hkt"])
        require(pair in directions and event not in seen, f"Unknown or duplicate {event}")
        seen.add(event)
        by_pair[pair]["eligible_hours"] += 1
        for k, tariff in enumerate(("fixed", "topup")):
            routine, expedited = (int(row[f"{tariff}_{mode}"]) for mode in ("routine", "expedited"))
            require(min(routine, expedited) >= 0 and not (routine and expedited), str(event))
            by_pair[pair]["fixed_hours" if k == 0 else "top_hours"] += int(routine + expedited > 0)
            for policy, amount in ((k * 2, routine), (k * 2 + 1, routine + expedited)):
                if amount:
                    totals[policy].update(
                        hours=1, promised=amount, reviews=int(policy % 2 == 1 and expedited > 0)
                    )
                    accepted[policy].add(pair)
    for pair, row in directions.items():
        for field in ("eligible_hours", "fixed_hours", "top_hours"):
            require(int(row[field]) == by_pair[pair][field], f"{pair} {field}")
    require(len(directions) == summary["frame"]["od"], "Sampling frame differs")
    require(sum(c["valid_hours"] for c in districts.values()) == summary["valid"], "Valid hours")
    require(len(seen) == summary["strict_eligible"][0], "Eligible hours")
    for counts, pairs, expected in zip(totals, accepted, summary["policy"], strict=True):
        counts.update(ods=len(pairs), districts=len({directions[p]["district"] for p in pairs}))
        require(dict(counts) == expected, f"Policy mismatch: {counts}")
    print(
        f"{len(directions):,} directions, {summary['valid']:,} valid route-hours, "
        f"{len(seen):,} eligible route-hours"
    )
    for name, counts in zip(
        ("Fixed/routine", "Fixed/selective", "Top-up/routine", "Top-up/selective"),
        totals,
        strict=True,
    ):
        print(
            f"{name}: {counts['hours']:,} hours, {counts['ods']} directions, "
            f"{counts['reviews']} expedited reviews, {counts['promised']:,} HK cents promised"
        )


if __name__ == "__main__":
    main()
