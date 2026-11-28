from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pandas as pd

from .config import Config
from .credential import CredentialIssuer, SoulboundCredential


def issue_daily_credentials(
    daily: pd.DataFrame,
    config: Config,
    *,
    simulation_start: datetime,
    issuer: CredentialIssuer | None = None,
) -> tuple[list[SoulboundCredential], pd.DataFrame]:
    credential_issuer = issuer or CredentialIssuer()
    thresholds = daily.groupby("_day_index")["median_population_score"].quantile(
        config.credential_percentile
    )
    events: list[dict[str, object]] = []
    credentials: list[SoulboundCredential] = []

    for rider_id, group in daily.groupby("rider_id", sort=True):
        rider_ref = str(rider_id)
        streak = 0
        for _day_index, row in group.sort_values("_day_index").iterrows():
            threshold = float(thresholds.loc[row["_day_index"]])
            qualified = (
                row["median_population_score"] <= threshold
                and row["covered_hours"] >= 12
                and row["observations"] >= 360
            )
            streak = streak + 1 if qualified else 0
            units = 0
            if qualified:
                units += config.credential_units_per_day
                if streak >= config.credential_streak_days:
                    units += config.credential_streak_bonus
                issued_at = simulation_start + timedelta(days=int(row["_day_index"]), hours=14)
                credentials.append(
                    credential_issuer.issue(
                        rider_ref,
                        units,
                        issued_at=issued_at.replace(tzinfo=UTC),
                        ttl_days=config.credential_ttl_days,
                    )
                )
            events.append(
                {
                    "rider_ref": rider_ref,
                    "day_index": int(row["_day_index"]),
                    "median_population_score": float(row["median_population_score"]),
                    "population_threshold": threshold,
                    "covered_hours": int(row["covered_hours"]),
                    "qualified": bool(qualified),
                    "streak": streak,
                    "units": units,
                }
            )
    return credentials, pd.DataFrame(events)
