# energy-pipeline

Builds one hourly table that joins the electricity consumption and production of
Provence-Alpes-Côte d'Azur with the weather in Marseille.

![tests](https://github.com/Mouhamadoukandji/energy-pipeline/actions/workflows/tests.yml/badge.svg)

## Data sources

Frozen copies are committed in `data/frozen/`:

| File | Content | Source |
|---|---|---|
| `consumption_paca.csv` | Consumption and production in PACA, every 15 or 30 min, since November 2024 (MW), `;` separated | [ODRÉ, éCO2mix regional open data](https://odre.opendatasoft.com/explore/dataset/eco2mix-regional-tr/) |
| `weather_marseille.csv` | Temperature, wind speed and humidity in Marseille, every hour (UTC) | [Open-Meteo](https://open-meteo.com/) |

## Installation

Requires Python 3.11 or newer (3.12 recommended).

**With uv**

```bash
git clone git@github.com:Mouhamadoukandji/energy-pipeline.git
cd energy-pipeline
uv sync
```

**With conda**

```bash
git clone git@github.com:Mouhamadoukandji/energy-pipeline.git
cd energy-pipeline
conda create -n mlops python=3.12
conda activate mlops
pip install -e . --group dev
```

Conda users: omit the `uv run` prefix in the commands below.

## Pipeline

```
ingest -> validate -> transform -> validate -> save
```

One command builds the hourly table `data/processed/energy_hourly.parquet`:

```bash
# from the frozen copy (works offline)
uv run python -m energy_pipeline.pipeline --source frozen

# from the live APIs (ODRÉ and Open-Meteo), last 10 days
uv run python -m energy_pipeline.pipeline --source api --days 10
```

The pipeline is idempotent: it can be re-run safely, any number of times, because new rows
replace the rows of the same hour instead of being appended twice.

If the data is invalid, the pipeline stops with exit code 1 and writes nothing.

## Usage in Python

```bash
uv run python -c "
import pandas as pd
from energy_pipeline.config import load_config
from energy_pipeline.transform import clean_consumption, clean_weather, build_hourly_table
config = load_config()
consumption = clean_consumption(pd.read_csv(config.data_dir / 'frozen' / 'consumption_paca.csv', sep=';'))
weather = clean_weather(pd.read_csv(config.data_dir / 'frozen' / 'weather_marseille.csv'))
print(build_hourly_table(consumption, weather))
"
```

On the frozen data the result has 18190 rows and 9 columns.

Settings (data folder, region, coordinates) are in `config.toml`. The data folder can be
overridden with the `DATA_DIR` environment variable.

## Tests and checks

```bash
uv run pytest
uv run ruff check
```

## Output columns

One row per UTC hour. Power values are the mean over the hour.

| Column | Meaning | Unit |
|---|---|---|
| `timestamp` | Start of the hour | UTC datetime |
| `consumption_mw` | Electricity consumption in PACA | MW |
| `solar_mw` | Solar production | MW |
| `wind_mw` | Wind production | MW |
| `hydro_mw` | Hydraulic production | MW |
| `thermal_mw` | Thermal (fossil) production | MW |
| `temperature_c` | Air temperature at 2 m in Marseille | °C |
| `wind_kmh` | Wind speed at 10 m in Marseille | km/h |
| `humidity_pct` | Relative humidity at 2 m in Marseille | % |

## Project structure

```
config.toml              settings (paths, region, coordinates)
src/energy_pipeline/     the code, as importable functions
  config.py              reads config.toml
  ingest.py              gets the raw data (APIs or frozen copy)
  validate.py            pandera schemas (raw consumption, hourly table)
  transform.py           cleaning and joining functions
  pipeline.py            the one command: ingest -> validate -> transform -> validate -> save
tests/                   automatic checks (pytest)
notebooks/               exploration only (archive)
data/frozen/             frozen copy of the data
data/processed/          output of the pipeline (not in Git)
```
## Automation

- **On every push and pull request:** the `tests` workflow (`.github/workflows/tests.yml`) installs the project with `uv sync --locked`, then runs `ruff check`, `ruff format --check` and `pytest`. The badge at the top of this README shows its status.
- **Every day at 05:17 UTC:** the `refresh data` workflow (`.github/workflows/refresh.yml`) runs the pipeline on the last 10 days from the APIs and commits `data/processed/energy_hourly.parquet` if it changed (commit `Refresh data YYYY-MM-DD` by `github-actions[bot]`). It can also be started manually with the **Run workflow** button.
- **Where to see the results:** the **Actions** tab of the repository (logs of each run), the commit history for the data refreshes. A failed run sends an email notification.