from __future__ import annotations

from datetime import UTC, datetime

import pandas as pd

from exporide.config import Config
from exporide.credential import CredentialIssuer
from exporide.incentives import issue_daily_credentials


def test_credentials_use_population_relative_exposure_not_deviation(
    small_config: Config,
) -> None:
    daily = pd.DataFrame(
        {
            "rider_id": [f"rider_{index:03d}" for index in range(10)],
            "_day_index": [0] * 10,
            "median_population_score": [index / 10 for index in range(10)],
            "median_score": [1 - index / 10 for index in range(10)],
            "covered_hours": [14] * 10,
            "observations": [840] * 10,
        }
    )
    credentials, events = issue_daily_credentials(
        daily,
        small_config,
        simulation_start=datetime(2026, 1, 5, 8, tzinfo=UTC),
        issuer=CredentialIssuer.from_seed(small_config.seed),
    )
    qualified = set(events.loc[events["qualified"], "rider_ref"])
    assert qualified == {f"rider_{index:03d}" for index in range(4)}
    assert len(credentials) == 4
