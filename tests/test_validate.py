import pandas as pd
import pandera.errors
import pytest

from energy_pipeline.validate import validate_hourly


def hourly_table(consumption):
    """A small correct hourly table: one row per value of consumption."""
    n = len(consumption)
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2025-01-01", periods=n, freq="1h", tz="UTC"),
            "consumption_mw": [float(value) for value in consumption],
            "solar_mw": [0.0] * n,
            "wind_mw": [50.0] * n,
            "hydro_mw": [-20.0] * n,
            "thermal_mw": [300.0] * n,
            "temperature_c": [8.5] * n,
            "wind_kmh": [12.0] * n,
            "humidity_pct": [70.0] * n,
        }
    )


def test_validate_hourly_accepts_a_correct_table():
    table = hourly_table([3000, 3200, 3100])
    assert validate_hourly(table).equals(table)


def test_validate_hourly_rejects_negative_consumption():
    table = hourly_table([3000, -40, 3100])
    with pytest.raises(pandera.errors.SchemaErrors):
        validate_hourly(table)
