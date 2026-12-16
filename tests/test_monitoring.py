from datetime import UTC, datetime

import pandas as pd

from energy_pipeline.monitoring import completeness, failed_checks, freshness


def hourly(start: str, hours: int) -> pd.DataFrame:
    return pd.DataFrame({"timestamp": pd.date_range(start, periods=hours, freq="1h", tz="UTC")})


def test_freshness_ok_when_recent():
    table = hourly("2026-01-01", 24)  # dernière ligne : 1er janvier, 23:00
    result = freshness(table, now=datetime(2026, 1, 2, 11, 0, tzinfo=UTC))
    assert result["age_hours"] == 12.0
    assert result["ok"]


def test_freshness_fails_after_nine_days():
    table = hourly("2026-01-01", 24)  # dernière ligne : 1er janvier, 23:00
    result = freshness(table, now=datetime(2026, 1, 10, 23, 0, tzinfo=UTC))
    assert result["age_hours"] == 9 * 24
    assert not result["ok"]


def test_completeness_counts_two_missing_days():
    table = hourly("2026-01-01", 40 * 24)
    end = table["timestamp"].max()
    gap = (table["timestamp"] > end - pd.Timedelta(days=5)) & (
        table["timestamp"] <= end - pd.Timedelta(days=3)
    )
    result = completeness(table[~gap])
    assert result["missing_hours"] == 48
    assert not result["ok"]


def summary(fresh: bool, drifted: bool) -> dict:
    return {
        "freshness": {"ok": fresh, "age_hours": 72.0 if fresh else 216.0},
        "completeness": {"ok": True, "missing_hours": 0},
        "drift": {"temperature_c": {"score": 0.4, "threshold": 0.1, "drifted": drifted}},
    }


def test_failed_checks_stops_on_freshness_not_on_drift():
    assert len(failed_checks(summary(fresh=False, drifted=False))) == 1
    assert failed_checks(summary(fresh=True, drifted=True)) == []
